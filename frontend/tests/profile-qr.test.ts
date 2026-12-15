import assert from 'node:assert/strict';
import test from 'node:test';
import { toQR } from 'toqr';
import { profileUrl } from '../src/coach/profileLinks.ts';
import { encodeProfileQr } from '../src/coach/profileQr.ts';

test('renders only the encoded production profile URL with a four-module quiet zone', () => {
  const url = profileUrl('Ученик 7?');
  const expectedUrl = 'https://forma.oryvanta.xyz/users/%D0%A3%D1%87%D0%B5%D0%BD%D0%B8%D0%BA%207%3F';
  assert.equal(url, expectedUrl);

  const encoded = encodeProfileQr(url);
  const size = encoded.extent - 8;
  const modules = new Uint8Array(size ** 2);
  for (const match of encoded.path.matchAll(/M(\d+) (\d+)h1v1h-1z/g)) {
    const x = Number(match[1]) - 4;
    const y = Number(match[2]) - 4;
    assert.ok(x >= 0 && x < size && y >= 0 && y < size);
    modules[y * size + x] = 1;
  }
  assert.deepEqual(modules, toQR(expectedUrl));
});

test('generates a QR code for a maximum-length Unicode username', () => {
  const url = profileUrl('🏋'.repeat(50));
  const result = encodeProfileQr(url);
  assert.ok(result.extent > 29);
  assert.ok(result.path.startsWith('M4 4h1v1h-1z'));
  assert.ok(result.extent <= 185);
});
