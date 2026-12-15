// The browser entry of every page (served as assets/app.js beside assets/alpine.esm.js).
// Alpine.js drives the page state: the dark-mode store behind the navbar's toggle and the
// filter of the catalogue pages. Flowbite JS (assets/flowbite.min.js) drives the navbar's
// collapse on its own.
import Alpine from './alpine.esm.js';

// Flowbite's key: the inline head script reads it before the first paint.
export const KEY = 'color-theme';

/** $store.theme: `dark`, and `toggle()`, which flips html.dark and remembers the choice. */
export function themeStore(win) {
  const html = win.document.documentElement;
  return {
    dark: html.classList.contains('dark'),
    toggle() {
      this.dark = !this.dark;
      html.classList.toggle('dark', this.dark);
      win.localStorage.setItem(KEY, this.dark ? 'dark' : 'light');
    },
  };
}

/** x-data="filter": hides the [data-filter-item] rows that do not hold every typed word and
 * keeps the query in the address (?q=), so a filtered list can be linked and reloaded. */
export function filter(win) {
  return () => ({
    q: new URLSearchParams(win.location.search).get('q') ?? '',
    shown: 0,
    init() {
      this.apply();
      this.$watch('q', () => this.apply());
    },
    apply() {
      const words = this.q.toLowerCase().split(/\s+/).filter(Boolean);
      let shown = 0;
      for (const row of this.$root.querySelectorAll('[data-filter-item]')) {
        const text = row.textContent.toLowerCase();
        row.hidden = !words.every((w) => text.includes(w));
        if (!row.hidden) shown += 1;
      }
      this.shown = shown;
      const url = new URL(win.location.href);
      if (this.q) url.searchParams.set('q', this.q);
      else url.searchParams.delete('q');
      win.history.replaceState(null, '', url);
    },
  });
}

Alpine.store('theme', themeStore(window));
Alpine.data('filter', filter(window));
window.Alpine = Alpine;
Alpine.start();
