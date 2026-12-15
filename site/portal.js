// Only link exhibits which directly document this object or episode.
const connections = [
  ['K04', 'J33'],
  ['J41', 'J33'],
  ['K03', 'J46'],
  ['J45', 'K06'],
  ['J32', 'J31'],
  ['J97', 'J99'],
  ['J27', 'J28'],
  ['J39'],
  [],
  ['K01'],
  ['K09', 'K10'],
  ['Y37'],
]
const boardById = new Map(boards.map((b) => [b.id, b]))
const esc = (t) => String(t).replace(/[&<>"']/g, (c) => '&#' + c.charCodeAt(0) + ';')
const areas = { 0: '院落题刻与门饰', 1: '川大英烈事迹展厅', 3: '江姐纪念展厅' }
const years = [
  [
    1944,
    1,
    26,
    '以“江志炜”之名入学',
    '江竹筠从重庆来到成都，考入国立四川大学农学院植物病虫害系。她住进女生院，今天的江姐纪念馆就建在这处旧址上。',
  ],
  [
    1945,
    4,
    16,
    '从植物病虫害系到农艺系',
    '入学后的第二年，江竹筠转入农艺系。七十多年后，一份《转系名册》让这段求学经历有了更清晰的记录。',
  ],
  [
    1946,
    6,
    10,
    '一封托同学办休学的信',
    '因党组织工作需要，江竹筠离开了校园。她写信请同学代办休学手续，把“江志炜”这个名字留在了川大的学籍记录里。',
  ],
]
function year(n) {
  const [y, i, pic, title, desc] = years[n]
  $('#yearTabs').innerHTML = years
    .map(([v], k) => `<button aria-pressed="${k === n}" onclick="year(${k})">${v}</button>`)
    .join('')
  $('#yearImage').src = 'images/' + pic + '.webp'
  $('#yearImage').alt = shots[pic - 1].title
  $('.yearphoto span').textContent = shots[pic - 1].title + '　·　三维重建'
  $('#yearText').innerHTML =
    `<h3>${title}</h3><p>${desc}</p><button class="inklink" onclick="detail(${i})">阅读${names[i]}　⟶</button>`
}
const paths = [
  [2, 9, 40, 64],
  [3, 0, 49, 51],
  [7, 7, 54, 39],
  [13, 11, 49, 24],
  [16, 3, 32, 25],
  [21, 9, 0, 0],
]
function destination(n) {
  const [v, i] = paths[n]
  room(0, i)
  if (v !== links[i][0]) focusView(v)
}
function routes() {
  const title = ['纪念馆门楼', '院中立像', '江姐纪念展厅', '川大英烈事迹展厅', '女生寝室', '剖顶总览']
  $('#mapspots').innerHTML = paths
    .slice(0, -1)
    .map(
      ([v, i, x, y], n) =>
        `<button aria-label="${title[n]}" onclick="destination(${n})" style="left:${x}%;top:${y}%">${n + 1}</button>`,
    )
    .join('')
  $('#routeList').innerHTML = paths
    .map(
      ([v, i], n) =>
        `<button onclick="destination(${n})"><i>${n === 5 ? '◇' : n + 1}</i>${title[n]}<span>↗</span></button>`,
    )
    .join('')
}
let zone = -1,
  page = 0
const pageSize = 6
const normalize = (t) =>
  t
    .normalize('NFKC')
    .toLowerCase()
    .replace(/[\s\p{P}]/gu, '')
const aliases = {
  J32: '转系名册 转专业 转系记录 1945年',
  J27: '休学名册 学生休学名册 1946年',
  J33: '入学记录 入学照 入学档案 1944年',
  J41: '江志炜入学 考入川大 1944年',
  J81: '领取困难补助名册',
  J45: '室友 同寝室',
  K04: '江姐立像 雕像',
  K01: '院门 大门',
  K06: '女生寝室 女生宿舍',
  K09: '红梅花窗 红梅与白鸽',
  K10: '红梅花窗 红梅与白鸽',
  J97: '院落浮雕',
  J99: '院落浮雕',
  J72: '女声社读书会',
}
const termsFor = (q) => q.trim().split(/\s+/).map(normalize).filter(Boolean)
// Permit short gaps inside titles, never across unrelated paragraphs.
function partialTitle(word, title) {
  if (word.length < 3 || word.length > 16) return false
  let ends = []
  for (const letter of word) {
    const next = []
    for (let i = 0; i < title.length; i++) {
      if (title[i] === letter && (!ends.length || ends.some((j) => i > j && i - j <= 4))) next.push(i)
    }
    if (!next.length) return false
    ends = next
  }
  return true
}
function score(terms, title, alias, body) {
  let total = 0
  for (const word of terms) {
    if (title.includes(word)) total += 8
    else if (alias.some((a) => a.includes(word))) total += 6
    else if (body.includes(word)) total += 3
    else if (partialTitle(word, title) || alias.some((a) => partialTitle(word, a))) total++
    else return -1
  }
  return total
}
const boardIndex = new Map(
  boards.map((b) => [
    b.id,
    [
      normalize(b.title),
      termsFor(aliases[b.id] || ''),
      normalize([b.body, b.note, areas[b.zone]].join('|')),
    ],
  ]),
)
function archiveScore(i, terms) {
  const r = records[i]
  const a = connections[i].flatMap((id) => boardIndex.get(id).slice(0, 2).flat())
  return score(
    terms,
    normalize(names[i] + '|' + r[1]),
    a,
    normalize(
      [types[r[0]], r[2], r[4], rooms[r[6]], ...links[i].map((v) => shots[v - 1].title)].join('|'),
    ),
  )
}
const preferred = ['J41', 'J45', 'J28', 'K03', 'J72', 'Y37']
const ordered = [
  ...preferred.map((id) => boardById.get(id)),
  ...boards.filter((b) => !preferred.includes(b.id)),
]
function openSearch() {
  $('#seek').value = $('#catalog input').value
  zone = -1
  search()
  location.hash = 'reading'
  $('#seek').focus({ preventScroll: true })
}
function search(p = 0) {
  const q = $('#seek').value.trim(),
    terms = termsFor(q)
  const hits = ordered
    .filter((b) => zone === -1 || zone === b.zone)
    .map((b) => ({ b, rank: score(terms, ...boardIndex.get(b.id)) }))
    .filter((a) => a.rank >= 0)
    .sort((a, b) => b.rank - a.rank)
    .map((a) => a.b)
  const related =
    terms.length && zone === -1 && !hits.length
      ? records.map((_, i) => i).filter((i) => archiveScore(i, terms) >= 0)
      : []
  page = p
  $('#zones').innerHTML = [-1, 3, 1, 0]
    .map(
      (n) =>
        `<button aria-pressed="${zone === n}" onclick="zone=${n};search()">${areas[n] || '全部展文'}</button>`,
    )
    .join('')
  $('#results').innerHTML =
    hits
      .slice(page * pageSize, (page + 1) * pageSize)
      .map((b) => {
        const t = b.body.replace(/\s+/g, ' '),
          j = Math.max(0, t.indexOf(terms[0]) - 14)
        return `<button class="result" onclick="openBoard('${b.id}')"><small>${areas[b.zone]}</small><b>${esc(b.title)}</b><span>${j ? '…' : ''}${esc(t.slice(j, j + 85))}</span><i>↗</i></button>`
      })
      .join('') ||
    related
      .map(
        (i) =>
          `<button class="result" onclick="detail(${i})"><small>未找到对应展文 · 查看相关档案</small><b>${names[i]}</b><span>${records[i][1]}</span><i>↗</i></button>`,
      )
      .join('') ||
    '<button class="inklink" onclick="zone=-1;document.getElementById(\'seek\').value=\'\';search()">未找到相关展文，查看全部</button>'
  $('#matches').textContent = '共 ' + hits.length + ' 条'
  $('#pages').innerHTML =
    hits.length <= pageSize
      ? ''
      : `<button onclick="search(page-1)" ${!page ? 'disabled' : ''}>← 上一页</button>　${page + 1} / ${Math.ceil(hits.length / pageSize)}　<button onclick="search(page+1)" ${(page + 1) * pageSize >= hits.length ? 'disabled' : ''}>下一页 →</button>`
}
function openBoard(id) {
  const b = boardById.get(id)
  visit(openBoard, id)
  const image = b.original ? 'boards/' + id + '.webp' : picture(b.shot)
  display(
    `<div class="detail board"><div class="visual"><div class="boardimg ${b.original ? 'original' : ''}"><img src="${image}" alt="${esc(b.title)}"></div><div class="legend">${b.original ? '线上馆原字版' : '三维重建 · 局部'}</div></div><article><div class="kicker">${areas[b.zone]}</div><h2>${esc(b.title)}</h2><p>${esc(b.body)}</p><small>${b.note ? esc(b.note) + '<br>' : ''}${b.original ? '据四川大学江姐纪念馆线上展板整理' : '据纪念馆院落重建资料整理'}</small><button class="primary" onclick="locate('${id}')">在三维展厅中查看　↗</button></article></div>`,
  )
}
async function locate(id) {
  const b = boardById.get(id),
    v = b.shot || (b.zone === 1 ? 13 : 7)
  visit(locate, id)
  display(
    `<div id="space"><div class="modebar"><strong>${areas[b.zone]}</strong><button id="read" onclick="goBack()">返回释文 ↗</button></div><div id="screen"><img src="${picture(v)}" alt=""><span class="status">正在定位展文…</span></div><div class="locator">${esc(b.title)}</div></div>`,
  )
  const ticket = generation,
    box = $('#screen'),
    msg = $('.status')
  try {
    api = await import('./scene.js?v=guide2')
    if (ticket === generation) await api.mount(box, { id: v, eye: b.eye, target: b.p, fov: b.fov }, msg)
  } catch (e) {
    msg.textContent = '当前无法打开三维场景，可返回阅读释文。'
  }
}
$('#seek').oninput = () => search()
const outside = boards.filter((b) => b.zone === 0).length
$('#reading .kicker').textContent =
  boards.length - outside + ' 块展板 · ' + outside + ' 处院落题刻与门饰'
year(0)
search()
routes()
const navigation = [...document.querySelectorAll('nav a')]
function track() {
  const active =
    innerHeight + scrollY >= document.documentElement.scrollHeight - 8
      ? navigation.at(-1)
      : navigation.filter((a) => $(a.hash).getBoundingClientRect().top < innerHeight * 0.33).at(-1) ||
        navigation[0]
  for (const a of navigation) a.toggleAttribute('aria-current', a === active)
}
window.addEventListener('scroll', track, { passive: true })
track()

const menuToggle = $('#menuToggle')
function menu(open) {
  menuToggle.setAttribute('aria-expanded', String(open))
  menuToggle.textContent = open ? '收起 ×' : '菜单 ☰'
}
menuToggle.onclick = () => menu(menuToggle.getAttribute('aria-expanded') !== 'true')
document.addEventListener('click', (e) => {
  if (e.target !== menuToggle) menu(false)
})
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && menuToggle.getAttribute('aria-expanded') === 'true') {
    menu(false)
    menuToggle.focus()
  }
})
document.addEventListener('focusin', (e) => {
  if (!e.target.closest('header')) menu(false)
})
matchMedia('(max-width: 400px)').addEventListener('change', () => menu(false))
