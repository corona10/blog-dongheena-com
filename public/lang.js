if (location.pathname === '/' && !localStorage.getItem('blog-lang') && navigator.language.toLowerCase().startsWith('ko')) {
  location.replace('/ko/');
}
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-lang-switch]').forEach(a =>
    a.addEventListener('click', () => localStorage.setItem('blog-lang', a.dataset.langSwitch)));
});
