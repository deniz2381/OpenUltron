import { afterEach, describe, expect, it } from 'vitest';
import page from '../pages/UltronPage.tsx?raw';
import tour from '../components/UltronTour.tsx?raw';
import { TR, setUiLang, tx, txNote } from './uiText';
import { ignoredNote } from './voiceCheck';

afterEach(() => setUiLang('en-US'));

describe('tx', () => {
  it('shows English unless Turkish is chosen', () => {
    expect(tx('Settings')).toBe('Settings');
    setUiLang('tr-TR');
    expect(tx('Settings')).toBe('Ayarlar');
    expect(tx('not translated')).toBe('not translated');
  });

  it('fills in placeholders', () => {
    expect(tx('{s} s', { s: 2 })).toBe('2 s');
    setUiLang('tr-TR');
    expect(tx('{s} s', { s: 2 })).toBe('2 sn');
  });

  it('keeps every placeholder in the translation', () => {
    const names = (s: string) => (s.match(/\{\w+\}/g) ?? []).sort();
    for (const [en, tr] of Object.entries(TR)) expect(names(tr), en).toEqual(names(en));
  });

  it('has Turkish for every text the window and the tour use', () => {
    const used = [...(page + tour).matchAll(/(?:\btx\(|<Rich s=)'([^']+)'/g)].map((m) => m[1]);
    expect(used.length).toBeGreaterThan(100);
    expect(used.filter((en) => !(en in TR))).toEqual([]);
  });

  it('translates the ignored-voice notes', () => {
    setUiLang('tr-TR');
    expect(txNote(ignoredNote('evet', { owner: false, short: false }))).toContain('senin sesin değil');
    expect(txNote(ignoredNote('evet', { owner: false, short: true }))).toContain('çok kısa');
  });
});
