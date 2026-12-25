import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { toggleCompact } from './state.mjs';

test('compact preference toggles both ways', () => {
  assert.equal(toggleCompact(false), true);
  assert.equal(toggleCompact(true), false);
});

test('action starts unpressed and has a visible focus indicator', () => {
  assert.match(readFileSync('index.html', 'utf8'), /<button[^>]+aria-pressed="false"/);
  assert.match(readFileSync('style.css', 'utf8'), /\.action:focus-visible\s*\{\s*outline:/);
});
