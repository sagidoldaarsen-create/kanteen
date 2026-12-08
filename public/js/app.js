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


// Lightweight interface translations. Product prices, order data and pickup
// times remain unchanged. The selected language is remembered in this browser.
(() => {
  const translations = {
    ru: {
      "Menu":"Меню","My orders":"Мои заказы","My account":"Личный кабинет","Account":"Личный кабинет","Recent orders":"Последние заказы","All orders":"Все заказы","Your profile":"Твой профиль","Class":"Класс","Member since":"Дата регистрации","Total orders":"Всего заказов","TOTAL ORDERS":"ВСЕГО ЗАКАЗОВ","ACTIVE":"АКТИВНЫЕ","NEW NOTICES":"НОВЫЕ УВЕДОМЛЕНИЯ","Active":"Активные","New notices":"Новые уведомления","Student personal area":"ЛИЧНЫЙ КАБИНЕТ УЧЕНИКА","Your recent activity":"Последняя активность","Order food":"Заказать еду","Orders & notifications":"Заказы и уведомления","Sign out":"Выйти","Username":"Имя пользователя","Create your student profile to keep your orders and KANTEEN notifications together.":"Создай профиль, чтобы хранить историю заказов и уведомления в одном месте.","3–20 characters. Use letters, numbers, dot, dash or underscore. This name is shown in your personal account.":"От 3 до 20 символов: буквы, цифры, точка, дефис или подчёркивание. Это имя будет отображаться в личном кабинете.","e.g. 8A or 8Ә":"Например, 8А","e.g. arsen_08":"Например, arsen_08","Menu":"Меню","My orders":"Мои заказы","Cart":"Корзина","Guide":"Инструкция","Create account":"Создать аккаунт","Create an account":"Создать аккаунт","New to KANTEEN?":"Впервые в KANTEEN?","Already registered?":"Уже зарегистрированы?","Welcome back":"С возвращением","Phone number":"Номер телефона","Password":"Пароль","Student sign in":"Вход ученика","Create student account":"Создать аккаунт ученика","Staff dashboard":"Панель сотрудника","Staff":"Персонал",
      "Good food. More break.":"Вкусная еда. Больше отдыха.","Canteen staff":"Сотрудники столовой",
      "Your break.":"Твой перерыв.","Your food. Your time.":"Твоя еда. Твоё время.","SCHOOL CANTEEN · DEMO":"ШКОЛЬНАЯ СТОЛОВАЯ · ДЕМО",
      "Choose a meal and a pickup time that fits your school break.":"Выбери еду и время получения, подходящее для твоего перерыва.",
      "Explore the menu":"Посмотреть меню","BREAK SMART":"УМНЫЙ ПЕРЕРЫВ","Ready when":"Будет готово","you are.":"к нужному времени.",
      "MADE FRESH AT SCHOOL":"СВЕЖЕЕ ИЗ ШКОЛЬНОЙ СТОЛОВОЙ","Today’s menu":"Меню на сегодня","Pick a favourite for your next break.":"Выбери любимое блюдо на следующий перерыв.",
      "Category":"Категория","All":"Все","Meals":"Основные блюда","Snacks":"Закуски","Drinks":"Напитки","Find something tasty":"Найти что-нибудь вкусное",
      "Search":"Найти","SOLD OUT":"РАСПРОДАНО","available":"в наличии","No matching food today. Try another category.":"Ничего не найдено. Попробуй другую категорию.",
      "Next pickup window today:":"Ближайшее время получения сегодня:","Back to menu":"Назад в меню","ONE LAST LOOK":"ПОСЛЕДНЯЯ ПРОВЕРКА",
      "Your cart":"Твоя корзина","Review your food before choosing a pickup break.":"Проверь заказ перед выбором времени получения.",
      "each":"за штуку","Update":"Обновить","Order summary":"Итого по заказу","Total":"Итого","Choose pickup time":"Выбрать время получения",
      "Payment is made at the canteen.":"Оплата производится в столовой.","Your cart is taking a break.":"Твоя корзина пока пуста.",
      "Add something from today’s menu and it’ll show up here.":"Добавь что-нибудь из сегодняшнего меню — и оно появится здесь.",
      "Browse the menu":"Открыть меню","ALMOST THERE":"ПОЧТИ ГОТОВО","Pick-up details":"Детали получения заказа",
      "Choose a time that works with your school break.":"Выбери время, подходящее для школьного перерыва.",
      "Please review sold-out or low-stock items in your cart.":"Проверь товары, которых нет в наличии или осталось мало.",
      "Name or nickname (optional)":"Имя или прозвище (необязательно)","Leave blank to stay anonymous":"Оставь пустым, чтобы остаться анонимным",
      "Choose a pickup window":"Выбери время получения","places left":"мест осталось","Place my order":"Оформить заказ",
      "Demo only. Online payment is not connected.":"Демо-версия. Онлайн-оплата не подключена.",
      "YOUR RECENT ACTIVITY":"ТВОЯ ПОСЛЕДНЯЯ АКТИВНОСТЬ","My orders":"Мои заказы","Your orders are saved in this browser for this demo.":"В этой демоверсии заказы сохраняются только в этом браузере.",
      "PICKUP CODE":"КОД ПОЛУЧЕНИЯ","Cancel order":"Отменить заказ","No orders yet.":"Заказов пока нет.",
      "After you place an order, its pickup code will appear here.":"После оформления здесь появится код получения заказа.",
      "ORDER PLACED":"ЗАКАЗ ОФОРМЛЕН","See you at the canteen":"До встречи в столовой","Show this pickup code to the canteen staff during your break.":"Покажи этот код сотруднику столовой во время перерыва.",
      "Pickup":"Получение","Status":"Статус","View my orders":"Посмотреть мои заказы",
      "CANTEEN STAFF":"СОТРУДНИКИ СТОЛОВОЙ","Staff sign in":"Вход для сотрудников","This area is for staff accounts set up by the school administration.":"Этот раздел предназначен для учётных записей сотрудников, созданных администрацией школы.",
      "Staff sign-in has not been set up for this demo yet.":"В этой демоверсии вход для сотрудников ещё не настроен.",
      "Username":"Имя пользователя","Password":"Пароль","Sign in":"Войти",
      "CANTEEN OPERATIONS":"УПРАВЛЕНИЕ СТОЛОВОЙ","Orders and menu stock for":"Заказы и остатки меню на","Sign out":"Выйти",
      "ORDERS ON DATE":"ЗАКАЗЫ ЗА ДЕНЬ","PICKUP REVENUE":"ВЫРУЧКА ЗА ВЫДАННЫЕ ЗАКАЗЫ","HANDED OVER":"ВЫДАНО",
      "PICKUP QUEUE":"ОЧЕРЕДЬ ЗАКАЗОВ","Orders":"Заказы","Active":"Активные","Filter":"Фильтр",
      "Search code, name or item...":"Поиск по коду, имени или товару...","Student":"Ученик","Save status":"Сохранить статус",
      "No orders in this view.":"В этом списке заказов нет.","MENU CONTROL":"УПРАВЛЕНИЕ МЕНЮ","Availability and prices":"Наличие и цены",
      "Price":"Цена","Stock":"Остаток","Available":"Доступно","Save":"Сохранить","New item name":"Название нового товара",
      "Price ₸":"Цена ₸","Short description":"Краткое описание","Add item +":"Добавить товар +",
      "Order placed":"Заказ оформлен","Preparing":"Готовится","Ready for pickup":"Готов к выдаче","Picked up":"Выдан","Cancelled":"Отменён",
      "Morning break":"Утренняя перемена","Short break":"Короткая перемена","Lunch":"Обед",
      "Dismiss message":"Закрыть сообщение","Search menu":"Поиск по меню","Add":"Добавить","Toasted bread with a delicious filling.":"Поджаренный хлеб с вкусной начинкой.","A warm, cheesy slice of pizza.":"Горячий кусочек пиццы с сыром.","A refreshing cold drink.":"Освежающий холодный напиток.","A sweet, cool treat.":"Сладкое холодное лакомство.","Today,":"Сегодня,","Tomorrow,":"Завтра,","item":"товар","items":"товаров"
    },
    kk: {
      "Menu":"Мәзір","My orders":"Менің тапсырыстарым","My account":"Жеке кабинет","Account":"Жеке кабинет","Recent orders":"Соңғы тапсырыстар","All orders":"Барлық тапсырыстар","Your profile":"Профилің","Class":"Сынып","Member since":"Тіркелген күні","Total orders":"Барлық тапсырыс","TOTAL ORDERS":"БАРЛЫҚ ТАПСЫРЫС","ACTIVE":"БЕЛСЕНДІ","NEW NOTICES":"ЖАҢА ХАБАРЛАМАЛАР","Active":"Белсенді","New notices":"Жаңа хабарламалар","Student personal area":"ОҚУШЫНЫҢ ЖЕКЕ КАБИНЕТІ","Your recent activity":"Соңғы әрекеттер","Order food":"Тапсырыс беру","Orders & notifications":"Тапсырыстар мен хабарламалар","Sign out":"Шығу","Username":"Пайдаланушы аты","Create your student profile to keep your orders and KANTEEN notifications together.":"Тапсырыстар мен хабарламаларды бір жерде сақтау үшін жеке профиль жаса.","3–20 characters. Use letters, numbers, dot, dash or underscore. This name is shown in your personal account.":"3–20 таңба: әріптер, сандар, нүкте, дефис немесе астын сызу. Бұл атау жеке кабинетте көрсетіледі.","e.g. 8A or 8Ә":"Мысалы, 8А","e.g. arsen_08":"Мысалы, arsen_08","Menu":"Мәзір","My orders":"Менің тапсырыстарым","Cart":"Себет","Guide":"Нұсқаулық","Create account":"Аккаунт ашу","Create an account":"Аккаунт ашу","New to KANTEEN?":"KANTEEN жүйесін алғаш рет қолданасыз ба?","Already registered?":"Тіркелгенсіз бе?","Welcome back":"Қайта қош келдіңіз","Phone number":"Телефон нөмірі","Password":"Құпиясөз","Student sign in":"Оқушы ретінде кіру","Create student account":"Оқушы аккаунтын жасау","Staff dashboard":"Қызметкер панелі","Staff":"Қызметкерлер",
      "Good food. More break.":"Дәмді ас. Көбірек үзіліс.","Canteen staff":"Асхана қызметкерлері",
      "Your break.":"Сенің үзілісің.","Your food. Your time.":"Сенің асың. Сенің уақытың.","SCHOOL CANTEEN · DEMO":"МЕКТЕП АСХАНАСЫ · ДЕМО",
      "Choose a meal and a pickup time that fits your school break.":"Үзіліс уақытыңа сай тағам мен алу уақытын таңда.",
      "Explore the menu":"Мәзірді көру","BREAK SMART":"ҮЗІЛІСТІ ТИІМДІ ӨТКІЗ","Ready when":"Дайын болады","you are.":"уақтылы.",
      "MADE FRESH AT SCHOOL":"МЕКТЕПТЕ ЖАҢА ДАЙЫНДАЛҒАН","Today’s menu":"Бүгінгі мәзір","Pick a favourite for your next break.":"Келесі үзіліске сүйікті тағамыңды таңда.",
      "Category":"Санат","All":"Барлығы","Meals":"Негізгі тағамдар","Snacks":"Тіскебасарлар","Drinks":"Сусындар","Find something tasty":"Дәмді тағам іздеу",
      "Search":"Іздеу","SOLD OUT":"САТЫЛЫП БІТТІ","available":"қолжетімді","No matching food today. Try another category.":"Сәйкес тағам табылмады. Басқа санатты таңда.",
      "Next pickup window today:":"Бүгінгі ең жақын алу уақыты:","Back to menu":"Мәзірге оралу","ONE LAST LOOK":"СОҢҒЫ ТЕКСЕРІС",
      "Your cart":"Сенің себетің","Review your food before choosing a pickup break.":"Алу уақытын таңдамас бұрын тапсырысыңды тексер.",
      "each":"бір данасы","Update":"Жаңарту","Order summary":"Тапсырыс қорытындысы","Total":"Барлығы","Choose pickup time":"Алу уақытын таңдау",
      "Payment is made at the canteen.":"Төлем асханада жасалады.","Your cart is taking a break.":"Себетің әзірге бос.",
      "Add something from today’s menu and it’ll show up here.":"Бүгінгі мәзірден тағам қоссаң, ол осында көрінеді.",
      "Browse the menu":"Мәзірді ашу","ALMOST THERE":"АЗ ҚАЛДЫ","Pick-up details":"Тапсырысты алу мәліметтері",
      "Choose a time that works with your school break.":"Мектеп үзілісіңе сәйкес уақытты таңда.",
      "Please review sold-out or low-stock items in your cart.":"Себеттегі сатылып біткен немесе аз қалған тауарларды тексер.",
      "Name or nickname (optional)":"Атың немесе лақап атың (міндетті емес)","Leave blank to stay anonymous":"Аноним қалу үшін бос қалдыр",
      "Choose a pickup window":"Алу уақытын таңда","places left":"орын қалды","Place my order":"Тапсырыс беру",
      "Demo only. Online payment is not connected.":"Тек демо. Онлайн төлем қосылмаған.",
      "YOUR RECENT ACTIVITY":"СОҢҒЫ ӘРЕКЕТТЕРІҢ","My orders":"Менің тапсырыстарым","Your orders are saved in this browser for this demo.":"Демода тапсырыстар тек осы браузерде сақталады.",
      "PICKUP CODE":"АЛУ КОДЫ","Cancel order":"Тапсырыстан бас тарту","No orders yet.":"Әзірге тапсырыс жоқ.",
      "After you place an order, its pickup code will appear here.":"Тапсырыс бергеннен кейін алу коды осында көрсетіледі.",
      "ORDER PLACED":"ТАПСЫРЫС ҚАБЫЛДАНДЫ","See you at the canteen":"Асханада кездескенше","Show this pickup code to the canteen staff during your break.":"Үзіліс кезінде бұл кодты асхана қызметкеріне көрсет.",
      "Pickup":"Алу уақыты","Status":"Мәртебесі","View my orders":"Тапсырыстарымды көру",
      "CANTEEN STAFF":"АСХАНА ҚЫЗМЕТКЕРЛЕРІ","Staff sign in":"Қызметкер ретінде кіру","This area is for staff accounts set up by the school administration.":"Бұл бөлім мектеп әкімшілігі жасаған қызметкер аккаунттарына арналған.",
      "Staff sign-in has not been set up for this demo yet.":"Бұл демода қызметкерлерге кіру әлі бапталмаған.",
      "Username":"Пайдаланушы аты","Password":"Құпиясөз","Sign in":"Кіру",
      "CANTEEN OPERATIONS":"АСХАНАНЫ БАСҚАРУ","Orders and menu stock for":"Осы күнге арналған тапсырыстар мен мәзір қоры:","Sign out":"Шығу",
      "ORDERS ON DATE":"КҮНДІК ТАПСЫРЫСТАР","PICKUP REVENUE":"БЕРІЛГЕН ТАПСЫРЫСТАР ТҮСІМІ","HANDED OVER":"БЕРІЛДІ",
      "PICKUP QUEUE":"ТАПСЫРЫСТАР КЕЗЕГІ","Orders":"Тапсырыстар","Active":"Белсенді","Filter":"Сүзгі",
      "Search code, name or item...":"Код, есім немесе тауар бойынша іздеу...","Student":"Оқушы","Save status":"Мәртебені сақтау",
      "No orders in this view.":"Бұл тізімде тапсырыс жоқ.","MENU CONTROL":"МӘЗІРДІ БАСҚАРУ","Availability and prices":"Қолжетімділік пен бағалар",
      "Price":"Бағасы","Stock":"Қор","Available":"Қолжетімді","Save":"Сақтау","New item name":"Жаңа тауар атауы",
      "Price ₸":"Бағасы ₸","Short description":"Қысқаша сипаттама","Add item +":"Тауар қосу +",
      "Order placed":"Тапсырыс қабылданды","Preparing":"Дайындалып жатыр","Ready for pickup":"Алуға дайын","Picked up":"Берілді","Cancelled":"Бас тартылды",
      "Morning break":"Таңғы үзіліс","Short break":"Қысқа үзіліс","Lunch":"Түскі ас",
      "Dismiss message":"Хабарламаны жабу","Search menu":"Мәзірден іздеу","Add":"Қосу","Toasted bread with a delicious filling.":"Дәмді салмасы бар қуырылған нан.","A warm, cheesy slice of pizza.":"Ірімшігі бар ыстық пицца тілімі.","A refreshing cold drink.":"Сергітетін салқын сусын.","A sweet, cool treat.":"Тәтті балмұздақ.","Today,":"Бүгін,","Tomorrow,":"Ертең,","item":"тауар","items":"тауар"
    }
  };
  const phraseKeys = Object.keys(translations.ru).sort((a,b)=>b.length-a.length);
  const originalText = new WeakMap();
  const renderedText = new WeakMap();
  const originalAttributes = new WeakMap();
  let currentLanguage = "ru";

  function translateText(value, dictionary) {
    let result = value;
    phraseKeys.forEach(key => {
      if (dictionary[key]) result = result.split(key).join(dictionary[key]);
    });
    return result;
  }

  function translateNode(node, dictionary) {
    if (!originalText.has(node)) originalText.set(node, node.nodeValue);
    const original = originalText.get(node);
    const translated = translateText(original, dictionary);
    if (node.nodeValue !== translated) node.nodeValue = translated;
    renderedText.set(node, translated);
  }

  function translateTree(root, dictionary) {
    if (root.nodeType === Node.TEXT_NODE) {
      if (!root.parentElement?.closest("script,style,.language-switch")) translateNode(root, dictionary);
      return;
    }
    if (root.nodeType !== Node.ELEMENT_NODE && root !== document) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      if (!node.parentElement?.closest("script,style,.language-switch")) translateNode(node, dictionary);
    }
  }

  function translateAttributes(dictionary) {
    const selector = "input[placeholder],input[aria-label],button[aria-label],img[alt]";
    document.querySelectorAll(selector).forEach(element => {
      ["placeholder", "aria-label", "alt"].forEach(attribute => {
        if (!element.hasAttribute(attribute)) return;
        let saved = originalAttributes.get(element);
        if (!saved) {
          saved = {};
          originalAttributes.set(element, saved);
        }
        if (!(attribute in saved)) saved[attribute] = element.getAttribute(attribute);
        element.setAttribute(attribute, translateText(saved[attribute], dictionary));
      });
    });
  }

  function applyLanguage(language) {
    currentLanguage = translations[language] ? language : "ru";
    const dictionary = translations[currentLanguage];
    document.documentElement.lang = currentLanguage === "kk" ? "kk" : "ru";
    document.querySelectorAll(".language-switch button").forEach(button => {
      const selected = button.dataset.lang === currentLanguage;
      button.classList.toggle("active", selected);
      button.setAttribute("aria-pressed", selected ? "true" : "false");
    });
    translateTree(document.body, dictionary);
    translateAttributes(dictionary);
    document.title = currentLanguage === "ru"
      ? "KANTEEN · Заказ еды в школе"
      : "KANTEEN · Мектеп асханасына тапсырыс";
  }

  document.querySelectorAll(".language-switch button").forEach(button => {
    button.addEventListener("click", () => {
      localStorage.setItem("kanteen-language", button.dataset.lang);
      applyLanguage(button.dataset.lang);
    });
  });

  // Translate content inserted after page load as well (flash messages,
  // refreshed sections, and other server/client-rendered fragments).
  const observer = new MutationObserver(records => {
    const dictionary = translations[currentLanguage];
    records.forEach(record => {
      record.addedNodes.forEach(node => {
        if (node.nodeType === Node.TEXT_NODE) {
          translateNode(node, dictionary);
        } else if (node.nodeType === Node.ELEMENT_NODE) {
          translateTree(node, dictionary);
        }
      });
    });
  });
  observer.observe(document.body, { childList: true, subtree: true });

  applyLanguage(localStorage.getItem("kanteen-language") || "ru");
})();
