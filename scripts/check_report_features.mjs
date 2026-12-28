// Real local UI + hosted login + verified catalogue. No mocked routes or seeded URLs.
import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';
import { readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
const accounts = JSON.parse(await readFile('.local/live-accounts.json','utf8'));
const browser = await chromium.launch({channel:'chromium',headless:true});
const page = await browser.newPage({viewport:{width:1440,height:1100}});
const results = [];
const hash = data => createHash('sha256').update(data).digest('hex');
let pageErrors = 0;
page.on('pageerror',()=>pageErrors++);
async function login(account) {
 await page.goto('http://127.0.0.1:5173/');
 await page.getByRole('button',{name:'Sign in',exact:true}).first().click();
 const dialog=page.getByRole('dialog');
 await dialog.getByLabel('Email address',{exact:true}).fill(account.email);
 await dialog.getByLabel('Password',{exact:true}).fill(account.password);
 await dialog.getByRole('button',{name:'Sign in',exact:true}).click();
 await expect(dialog).toHaveCount(0);
}
async function search(query,fresh=false) {
 await page.getByRole('button',{name:'Find a report',exact:true}).first().click();
 await page.getByLabel('What annual report are you looking for?').fill(query);
 await page.getByLabel('Search live sources again').setChecked(fresh);
 const done=new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>{page.off('response',listener);reject(new Error('Search timeout'));},180000);
  async function listener(response) {
   if(!response.url().includes('/api/tasks/')||response.status()!==200)return;
   const task=await response.json().catch(()=>null);
   if(task && !['pending','queued','running'].includes(task.status)) {
    clearTimeout(timer);page.off('response',listener);resolve(task);
   }
  }
  page.on('response',listener);
 });
 await page.getByRole('button',{name:'Find report',exact:true}).click();
 return await done;
}
try {
 await login(accounts.find(a=>a.label.toLowerCase()==='a'));
 const queries=['Tullow Oil 2024 annual report','Hermès International 2022 annual report','Madhya Bharat Agro Products Limited FY 2023–2024 annual report','トヨタ自動車株式会社 2024 有価証券報告書'];
 for(let index=0;index<queries.length;index++) {
  const task=await search(queries[index]);
  const result={query:queries[index],status:task.status,cache_hit:task.cache_hit,provider_usage:task.provider_usage,report:task.report};
  results.push(result);
  await writeFile('.local/features-browser-live.json',JSON.stringify({results,pageErrors},null,2));
  if(task.status!=='completed')continue;
  await page.getByText('Why this report is verified',{exact:true}).click();
  await expect(page.locator('.evidence')).toContainText(task.report.company_name);
  const nav=page.getByRole('navigation',{name:'Financial statement pages'});
  const destinations=['balance_sheet','income_statement','cash_flows','notes','audit_opinion'].map(key=>task.report.evidence.navigation[key]);
  result.destinations=[];
  for(let i=0;i<destinations.length;i++){
   const dest=destinations[i];
   const button=nav.getByRole('button').nth(i);
   await button.click();
   const iframe=page.locator('.pdf-preview iframe');
   await expect(iframe).toHaveAttribute('src',new RegExp('#page='+dest.physical_page+'$'),{timeout:60000});
   await expect(page.locator('.navigation-status')).toBeFocused();
   result.destinations.push({physical_page:dest.physical_page,basis:dest.basis,fragment_matches:true});
   if(i===0||i===4){
    await iframe.scrollIntoViewIfNeeded();
    await page.waitForTimeout(1800);
    await page.locator('.pdf-preview').screenshot({path:'.local/features-viewer-'+index+'-'+i+'.png'});
   }
  }
  result.preview_sha256=await page.locator('.pdf-preview iframe').evaluate(async frame=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await (await fetch(frame.src.split('#')[0])).arrayBuffer()))).map(b=>b.toString(16).padStart(2,'0')).join(''));
  const popupPromise=page.waitForEvent('popup');
  await page.getByRole('button',{name:'Open',exact:true}).click();
  const popup=await popupPromise;
  await expect.poll(()=>popup.url(),{timeout:60000}).toContain('blob:');
  result.open_sha256=await page.evaluate(async url=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await (await fetch(url.split('#')[0])).arrayBuffer()))).map(b=>b.toString(16).padStart(2,'0')).join(''),popup.url());
  await popup.close();
  const dlPromise=page.waitForEvent('download');
  await page.getByRole('button',{name:'Download',exact:true}).click();
  const dl=await dlPromise;
  const path='.local/features-document-'+index+'.pdf';await dl.saveAs(path);
  result.download_sha256=hash(await readFile(path));
  result.controls_same_verified_bytes=[result.preview_sha256,result.open_sha256,result.download_sha256].every(h=>h===task.report.sha256);
  if(!result.controls_same_verified_bytes)throw new Error('PDF controls hash mismatch');
  result.evidence_panel=true;
 }
 await writeFile('.local/features-browser-live.json',JSON.stringify({results,pageErrors},null,2));
 console.log(JSON.stringify({cases:results.map(r=>({query:r.query,status:r.status,cache_hit:r.cache_hit,controls:r.controls_same_verified_bytes})),pageErrors}));
} finally { await writeFile('.local/features-browser-live.json',JSON.stringify({results,pageErrors},null,2));await browser.close(); }

