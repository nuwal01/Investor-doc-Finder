// Real local UI acceptance for filters and private feedback; no mocked routes.
import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';
import { readFile, writeFile } from 'node:fs/promises';
const accounts=JSON.parse(await readFile('.local/live-accounts.json','utf8'));
const browser=await chromium.launch({channel:'chromium',headless:true});
const page=await browser.newPage({viewport:{width:1440,height:1000}});
const evidence={checked_at:new Date().toISOString(),mocked:false,tasks:[],feedback:{}};
async function login(label){
 await page.goto('http://127.0.0.1:5173/');
 await page.getByRole('button',{name:'Sign in',exact:true}).first().click();
 const account=accounts.find(a=>a.label.toLowerCase()===label),dialog=page.getByRole('dialog');
 await dialog.getByLabel('Email address',{exact:true}).fill(account.email);
 await dialog.getByLabel('Password',{exact:true}).fill(account.password);
 await dialog.getByRole('button',{name:'Sign in',exact:true}).click();
 await expect(dialog).toHaveCount(0);
}
async function complete(action){
 const result=new Promise((resolve,reject)=>{
 const timer=setTimeout(()=>{page.off('response',listener);reject(new Error('Search timeout'));},180000);
 async function listener(response){
  if(!response.url().includes('/api/tasks/')||response.status()!==200||response.request().method()!=='GET')return;
  const task=await response.json();
  if(!['pending','running'].includes(task.status)){clearTimeout(timer);page.off('response',listener);resolve(task);}
 }
 page.on('response',listener);
 });
 await action();const task=await result;
 evidence.tasks.push({status:task.status,cache_hit:task.cache_hit,filters:task.filters,applied_constraints:task.applied_constraints,provider_usage:task.provider_usage});
 return task;
}
try{
 await login('a');
 await page.getByLabel('What annual report are you looking for?').fill('Tullow Oil 2024 annual report');
 await page.getByText('Optional filters',{exact:true}).click();
 await page.getByLabel('Company country / jurisdiction').fill('GB');
 await page.getByLabel('Report language',{exact:true}).fill('en');
 await page.getByLabel('Financial year / reporting period').fill('2023');
 await page.getByRole('combobox',{name:'Financial statements',exact:true}).selectOption('consolidated');
 const conflict=await complete(()=>page.getByRole('button',{name:'Find report',exact:true}).click());
 expect(conflict.status).toBe('clarification');
 expect(conflict.provider_usage.exa).toBe(0);
 await expect(page.getByRole('alert')).toContainText('Resolve conflicting constraints');
 await page.getByLabel('Financial year / reporting period').fill('2024');
 await page.getByLabel('Your answer').fill('Tullow Oil 2024 annual report');
 const corrected=await complete(()=>page.getByRole('button',{name:'Continue search',exact:true}).click());
 expect(corrected.status).toBe('completed');expect(corrected.cache_hit).toBeTruthy();
 expect(corrected.report.evidence.issuer_jurisdiction.country).toBe('GB');
 await page.getByLabel('Search live sources again').check();
 const fresh=await complete(()=>page.getByRole('button',{name:'Find report',exact:true}).click());
 expect(fresh.status).toBe('completed');expect(fresh.cache_hit).toBeFalsy();
 expect(fresh.provider_usage.exa).toBeGreaterThan(0);
 expect(fresh.report.evidence.financial_statement_scope).toBe('consolidated');
 await page.getByLabel('Search live sources again').uncheck();
 const warm=await complete(()=>page.getByRole('button',{name:'Find report',exact:true}).click());
 expect(warm.status).toBe('completed');expect(warm.cache_hit).toBeTruthy();expect(warm.provider_usage.exa).toBe(0);
 await page.getByText('Report an issue',{exact:true}).click();
 await expect(page.getByRole('button',{name:'Submit issue',exact:true})).toBeEnabled();
 await page.getByLabel('Issue reason').selectOption('wrong_type');
 await page.getByLabel('Optional comment').fill('Local acceptance check: <b>plain text only</b>. This is not an assertion that the report is wrong.');
 let response=page.waitForResponse(r=>r.url().endsWith('/issues')&&r.request().method()==='POST');
 await page.getByRole('button',{name:'Submit issue',exact:true}).click();
 const first=await (await response).json();
 await expect(page.locator('.issue-submissions')).toContainText('<b>plain text only</b>');
 expect(await page.locator('.issue-submissions b').count()).toBe(0);
 response=page.waitForResponse(r=>r.url().endsWith('/issues')&&r.request().method()==='POST');
 await page.getByRole('button',{name:'Submit issue',exact:true}).click();
 const duplicate=await (await response).json();
 expect(duplicate.id).toBe(first.id);expect(duplicate.duplicate).toBe(true);
 evidence.feedback={submitted:true,deduplicated:true,plain_text:true,review_status:first.review_status};
 await page.getByRole('button',{name:'Sign out',exact:true}).first().click();
 await login('b');
 await page.getByLabel('What annual report are you looking for?').fill('Tullow Oil 2024 annual report');
 await complete(()=>page.getByRole('button',{name:'Find report',exact:true}).click());
 response=page.waitForResponse(r=>r.url().endsWith('/issues')&&r.request().method()==='GET');
 await page.getByText('Report an issue',{exact:true}).click();
 const own=await (await response).json();
 expect(own.some(r=>r.id===first.id)).toBe(false);
 await expect(page.locator('.issue-submissions')).toHaveCount(0);
 evidence.feedback.account_b_cannot_see_account_a=true;
 console.log(JSON.stringify(evidence));
}finally{await writeFile('.local/features-filters-feedback.json',JSON.stringify(evidence,null,2));await browser.close();}

