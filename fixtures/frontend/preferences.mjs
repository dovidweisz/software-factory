import { toggleCompact } from './state.mjs';

const button = document.querySelector('.action');
button.addEventListener('click', () => {
  const compact = toggleCompact(button.getAttribute('aria-pressed') === 'true');
  button.setAttribute('aria-pressed', String(compact));
  document.body.style.margin = compact ? '1rem' : '';
});
