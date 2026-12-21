(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const controls = document.querySelector(".article-controls");
  const search = $("article-search"), book = $("article-book-filter");
  const topic = $("article-topic-filter"), sort = $("article-sort");
  const grid = $("article-grid"), count = $("article-count"), empty = $("article-empty");
  const normalize = value => String(value || "").toLocaleLowerCase().normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
  const cards = new Map([...grid.children].map(c => [c.dataset.slug,c]));
  const records = JSON.parse($("article-index").textContent).map(data => {
    const card = cards.get(data.slug);
    return {data, card, title: normalize(data.title), tags: normalize(data.tags.join(" ")),
      subtitle: normalize(data.subtitle), summary: normalize(data.summary), body: normalize(data.bodyText), books: normalize(data.bookText)};
  });
  const initial = new URLSearchParams(location.search);
  if ([...book.options].some(o => o.value === initial.get("book"))) book.value = initial.get("book");
  if ([...topic.options].some(o => o.value === initial.get("topic"))) topic.value = initial.get("topic");
  if (initial.has("q")) search.value = initial.get("q");
  let explicitSort = initial.has("sort");
  if ([...sort.options].some(o => o.value === initial.get("sort"))) sort.value = initial.get("sort");
  else if (search.value.trim()) sort.value = "relevance";
  const newest = (a,b) => (b.data.date || "").localeCompare(a.data.date || "") || a.data.title.localeCompare(b.data.title);
  const oldest = (a,b) => {
    if (!a.data.date || !b.data.date) return newest(a,b);
    return a.data.date.localeCompare(b.data.date) || a.data.title.localeCompare(b.data.title);
  };
  function filter() {
    const words = normalize(search.value).split(" ").filter(Boolean);
    const theme = Number(book.value);
    let visible = [];
    for (const r of records) {
      const fields = [[r.title,12],[r.tags,8],[r.subtitle,6],[r.summary,4],[r.books,3],[r.body,1]];
      const match = (!theme || r.data.books.includes(theme)) &&
        (!topic.value || r.data.tags.includes(topic.value)) &&
        words.every(word => fields.some(([field]) => field.includes(word)));
      r.score = words.reduce((total,word) => total + fields.reduce((n,[field,weight]) => n+(field.includes(word)?weight:0),0),0);
      r.card.hidden = !match;
      if (match) visible.push(r);
    }
    const compare = sort.value === "az" ? (a,b)=>a.data.title.localeCompare(b.data.title) :
      sort.value === "old" ? oldest : sort.value === "relevance" ? (a,b)=>b.score-a.score||newest(a,b) : newest;
    visible.sort(compare);
    visible.forEach(r=>grid.appendChild(r.card));
    count.textContent = `${visible.length} of ${records.length} articles`;
    empty.hidden = visible.length !== 0;
    const params = new URLSearchParams();
    if (search.value.trim()) params.set("q",search.value.trim());
    if (book.value) params.set("book",book.value);
    if (topic.value) params.set("topic",topic.value);
    if (explicitSort) params.set("sort",sort.value);
    const next = location.pathname+(params.size?"?"+params.toString():"")+location.hash;
    if (next !== location.pathname+location.search+location.hash) history.replaceState(null,"",next);
  }
  search.addEventListener("input",()=>{
    if (!explicitSort) sort.value=search.value.trim()?"relevance":"new";
    filter();
  });
  [book,topic].forEach(control=>control.addEventListener("change",filter));
  sort.addEventListener("change",()=>{explicitSort=true;filter()});
  $("article-clear").addEventListener("click",()=>{
    search.value="";book.value="";topic.value="";sort.value="new";explicitSort=false;filter();search.focus();
  });
  controls.hidden=false;
  filter();
})();
