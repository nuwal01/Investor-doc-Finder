import assert from 'node:assert/strict';
import { once } from 'node:events';
import { createServer } from 'node:http';
import test from 'node:test';
import startFixture from './tests/start-fixture.ts';

test('failed startup preserves the listener and each successful teardown releases the port', async () => {
  const url = 'http://127.0.0.1:4173';
  const sentinel = createServer((_req, res) => res.end('owned sentinel'));
  const ready = once(sentinel, 'listening');
  sentinel.listen(4173, '127.0.0.1');
  await ready;
  try {
    await assert.rejects(startFixture(), /port 4173 is already in use/i);
    assert.equal(await (await fetch(url)).text(), 'owned sentinel');
  } finally {
    await new Promise((resolve, reject) => sentinel.close(error => error ? reject(error) : resolve()));
  }
  for (let i = 0; i < 2; i++) {
    const close = await startFixture();
    try {
      const response = await fetch(url);
      assert.equal(response.status, 200);
      assert.match(await response.text(), /src\/main\.tsx/);
    } finally {
      await close();
    }
  }
});
