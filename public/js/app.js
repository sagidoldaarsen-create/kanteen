// Menu search and category filters run in the browser for instant feedback.
document.addEventListener('DOMContentLoaded', () => {
  const cards = [...document.querySelectorAll('.product-card')];
  const search = document.querySelector('#menu-search');
  const filterButtons = [...document.querySelectorAll('.filter-btn')];
  const noResults = document.querySelector('#no-results');
  let category = 'All';
  function updateMenu() {
    const term = (search?.value || '').trim().toLowerCase();
    let visible = 0;
    cards.forEach(card => {
      const matches = (category === 'All' || card.dataset.category === category) && card.dataset.name.includes(term);
      card.classList.toggle('hidden', !matches);
      if (matches) visible++;
    });
    noResults?.classList.toggle('hidden', visible !== 0);
  }
  filterButtons.forEach(button => button.addEventListener('click', () => {
    category = button.dataset.category;
    filterButtons.forEach(item => item.classList.toggle('selected', item === button));
    updateMenu();
  }));
  search?.addEventListener('input', updateMenu);
  const staffSearch = document.querySelector('#staff-search');
  staffSearch?.addEventListener('input', () => {
    const term = staffSearch.value.trim().toLowerCase();
    document.querySelectorAll('.staff-order').forEach(card => {
      card.classList.toggle('filtered-out', !card.dataset.search.includes(term));
    });
  });
  document.querySelectorAll('.flash').forEach(message => setTimeout(() => message.remove(), 4500));
});
