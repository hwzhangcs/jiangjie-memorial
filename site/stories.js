const $ = (s) => document.querySelector(s),
  modal = $('dialog')
const sources = [
  ['四川大学新闻网 · 江姐在校期间新史料', 'https://news.scu.edu.cn/info/1146/27352.htm'],
  ['四川大学档案馆 · 四川大学的“新三馆”', 'https://archives.scu.edu.cn/info/1015/3604.htm'],
  ['四川大学江姐纪念馆 · 线上馆', ''],
]
const source = (n) =>
  !sources[n][1]
    ? sources[n][0]
    : '<a target="_blank" rel="noopener" href="' + sources[n][1] + '">' + sources[n][0] + ' ↗</a>'
const types = ['全部', '院落故事', '史料摘编', '三维空间']
const rooms = ['', '川大英烈事迹展厅', '景观院落', '江姐纪念展厅', '女生寝室']
// Type, title, date or place, image, description, source, room, next record
const records = [
  [
    1,
    '从一张入学照到院中立像',
    '女生院旧址',
    '3',
    '她怀里抱着书，身后是女生院的影壁。雕塑家段禹农创作这尊江姐立像时，参照的是她在川大入学登记表上的照片。|那张登记表上，江姐用的名字是“江志炜”。',
    0,
    2,
    1,
  ],
  [
    2,
    '江志炜，农学院新生',
    '1944 年',
    '国立四川大学',
    '江竹筠在川大求学时用的名字是江志炜。1944 年，她按照党组织安排，从重庆来到成都，考入国立四川大学农学院植物病虫害系。|她住进了学校的女生院。今天，从望江校区东门附近走进纪念馆，就来到了她当年生活的地方。',
    0,
    4,
    2,
  ],
  [
    1,
    '女生院的旧址',
    '望江校区',
    '5',
    '院墙、树木和木格窗围出一方庭院。今天的纪念馆仍能看到女生院的格局。|1944 至 1946 年，江竹筠在川大读书时住在这里。2018 年，川大师生在旧址筹建纪念展。次年，这里正式定名为江姐纪念馆。',
    1,
    4,
    3,
  ],
  [
    3,
    '一间寝室里的求学时光',
    '女生寝室',
    '16',
    '同宿舍的董绛云回忆，江竹筠能体谅别人的处境，也从不把自己的习惯强加给别人。她记住的是一个很好相处的朋友。|纪念馆依据同时代人的回忆复原了寝室。透过书桌旁的门，可以望见她们共同生活过的院子。',
    0,
    4,
    4,
  ],
  [
    2,
    '《转系名册》里的专业变动',
    '1945 年',
    '转系名册',
    '1945 年，江竹筠从植物病虫害系转到了农艺系。两个系都属于农学院。|2018 年，川大公布新发现的四件江姐在校期间的实物档案，《转系名册》是其中之一。',
    0,
    3,
    5,
  ],
  [
    1,
    '灰砖墙上的校园往事',
    '院落浮雕',
    '41',
    '沿着灰砖墙走，可以看到李实育事件、三教授事件等校园往事。选择一幅浮雕，再对照展文读一读画面背后的故事。|院内的八组浮雕取材于江姐在校学习、生活和指导进步学生团体开展活动的经历。',
    0,
    2,
    6,
  ],
  [
    2,
    '同学代办的休学手续',
    '1946 年 8 月',
    '学生休学名册',
    '1946 年 8 月，因党组织工作需要，江竹筠请同学代办休学手续，在川大的求学经历至此告一段落。|把《学生休学名册》和上一年的《转系名册》放在一起，便能读出她在农学院的两次学籍变动。',
    0,
    3,
    7,
  ],
  [
    3,
    '走进江姐纪念展厅',
    '江姐纪念展厅',
    '7',
    '展板沿着墙面转折，老照片穿插在文字之间。拖动视角，沿展墙寻找人物照片，再退回入口看看展板的排列顺序。|网页里的求学记录按年份编排，展厅则保留了线上馆的空间顺序。',
    2,
    3,
    8,
  ],
  [
    1,
    '女生院里的看报桌',
    '女生院旧址',
    '37',
    '桌上摊着报纸，几只搪瓷杯放在桌边。切换到「方桌与报刊」，可以近看桌面上的陈设。|这张铜制看报方桌和墙上的浮雕一起，讲述江姐与同学们在川大的日常生活。',
    0,
    2,
    9,
  ],
  [
    3,
    '从院门看进女生院',
    '景观院落',
    '2',
    '先看门楼的瓦檐和灰砖，再沿两侧院墙转动视角。这个入口将校园与纪念馆的展陈空间连在一起。|切换到剖顶总览，可以看到前后两排展馆与院落之间的位置关系。',
    2,
    2,
    10,
  ],
  [
    1,
    '红梅与白鸽',
    '院落花窗',
    '31',
    '红色镂空屏上，梅枝从一侧伸向另一侧，白鸽停在枝间。透过枝条的空隙，还能看见身后的树木和灰墙。|沿着花窗一侧的通道，可以走到月洞门。',
    1,
    2,
    11,
  ],
  [
    3,
    '从江姐到川大英烈',
    '川大英烈事迹展厅',
    '13',
    '这里的展陈从一位校友扩展到多位川大英烈。两侧展墙上，人物肖像与生平介绍并排陈列。|江姐纪念馆同时加挂“四川大学革命英烈事迹陈列馆”馆名。两处展厅共同讲述川大师生的革命经历。',
    1,
    1,
    0,
  ],
]
let idx = 0,
  filter = 0,
  expanded = false
const stops = [
  [
    0,
    '江姐立像',
    0.6,
    0.56,
    '1944 年，江竹筠以“江志炜”之名考入国立四川大学。<br>今天，女生院里的一尊立像，留住了她入学时的模样。',
  ],
  [
    2,
    '女生院',
    0.52,
    0.45,
    '在川大求学的两年里，江竹筠住在女生院。<br>今天的纪念馆就建在她生活过的地方。',
  ],
  [
    10,
    '红梅花窗',
    0.534,
    0.226,
    '红梅枝头，几只白鸽停在镂空的花窗上。<br>顺着窗格向里望，还能看见女生院的树影与灰墙。',
  ],
  [3, '女生寝室', 0.54, 0.53, '从一间寝室，读一段求学往事。<br>借助三维重建，看看女生院里的陈设。'],
]
$('#stops').innerHTML = stops
  .map(
    ([id, title], n) =>
      `<button onclick="slide(${n})"><img src="thumb/${records[id][3]}.webp" alt=""><span>${title}</span></button>`,
  )
  .join('')
function placeSpot() {
  const bg = $('.landscape'),
    pin = $('#spot'),
    [, , x, y] = stops[idx]
  const w = bg.offsetWidth,
    h = bg.offsetHeight,
    aspect = 5 / 3
  const ww = Math.max(w, h * aspect),
    hh = ww / aspect
  const compact = innerWidth <= 800
  const focus = idx === 3 ? 0.71 : 0.5
  bg.style.backgroundPosition = focus * 100 + '% ' + (compact ? 50 : 27) + '%'
  const px = bg.offsetLeft + ww * (compact && idx === 0 ? 0.5 : x) + (w - ww) * focus
  const py = bg.offsetTop + hh * y + (h - hh) * (compact ? 0.5 : 0.27)
  pin.style.left = px + 'px'
  pin.style.top = Math.min(py, h * (compact ? 0.58 : 0.75)) + 'px'
  pin.classList.toggle('leftLabel', (compact && idx === 0) || px > innerWidth - 174)
}
function slide(n) {
  idx = n
  const [id, name, , , intro] = stops[n]
  const bg = $('.landscape')
  $('.copy p').innerHTML = intro
  $('.copy .primary').onclick = () => detail(id)
  $('.copy .ghost').onclick = () => roam([3, 26, 31, 16][n])
  $('#spot span').textContent = name + '　↗'
  $('#spot').onclick = () => detail(id)
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches)
    bg.animate([{ opacity: 0.38 }, { opacity: 1 }], { duration: 400 })
  bg.style.backgroundImage = 'url(' + picture(records[id][3]) + ')'
  document
    .querySelectorAll('#stops button')
    .forEach((btn, j) => btn.setAttribute('aria-pressed', n === j))
  placeSpot()
}
new ResizeObserver(placeSpot).observe($('.landscape'))
let current = null,
  trail = [],
  restoring = false
function visit(fn, ...args) {
  if (!restoring && modal.open && current) trail.push(current)
  if (!modal.open) trail = []
  current = [fn, ...args]
  $('#previous').hidden = !trail.length
}
function goBack() {
  if (!trail.length) return modal.close()
  const [fn, ...args] = trail.pop()
  restoring = true
  try {
    fn(...args)
  } finally {
    restoring = false
  }
}
modal.oncancel = (e) => {
  if (trail.length) {
    e.preventDefault()
    goBack()
  }
}
function visual([t, title, when, file], card = false) {
  return t === 2
    ? '<div class="sheet"><b>史料摘编</b>' + file + '<em>' + when + '</em></div>'
    : '<img loading="lazy" src="' +
        (card ? 'cards/' + file + '.webp' : picture(file)) +
        '" alt="' +
        title +
        '">'
}
const names = [
  '江姐立像',
  '入学记录',
  '女生院旧址',
  '女生寝室',
  '转系名册',
  '院落浮雕',
  '休学名册',
  '江姐纪念展厅',
  '看报桌',
  '景观院落',
  '红梅花窗',
  '川大英烈事迹展厅',
]
function render() {
  $('#tabs').innerHTML = types
    .map(
      (t, i) =>
        `<button class="${i === filter ? 'active' : ''}" onclick="filter=${i};render()">${t}</button>`,
    )
    .join('')
  const q = $('input').value.trim().replace(/\s/g, '')
  const terms = termsFor($('input').value)
  const list = records
    .map((r, i) => ({ r, i, rank: archiveScore(i, terms) }))
    .filter(({ r, rank }) => (!filter || r[0] === filter) && rank >= 0)
    .sort((a, b) => b.rank - a.rank)
  $('#count').textContent = '共 ' + list.length + ' 条'
  const show = expanded || filter || q
  $('#expandGrid').hidden = !!(filter || q || list.length <= 6)
  $('#expandGrid').textContent = expanded ? '收起档案 ↑' : '展开全部档案 ↓'
  $('#grid').innerHTML =
    (show ? list : list.slice(0, 6))
      .map(
        ({ r, i }) =>
          `<button class="card" onclick="detail(${i})"><div class="pic">${visual(r, true)}<span>${names[i]}</span></div><div class="meta"><b>${types[r[0]]}</b>${names[i] === r[2] ? '' : '　 /　' + r[2]}</div><h3>${r[1]}</h3></button>`,
      )
      .join('') || '<button onclick="reset()">未找到匹配档案，查看全部 ↗</button>'
}
$('#expandGrid').onclick = () => {
  expanded = !expanded
  render()
  if (!expanded) $('#catalog').scrollIntoView()
}
function reset() {
  filter = 0
  $('input').value = ''
  render()
}
function display(html) {
  stopRoom()
  $('#content').innerHTML = html
  if (!modal.open) modal.showModal()
  modal.classList.toggle('spatial', !!$('#space'))
  modal.scrollTop = 0
  modal.setAttribute('aria-label', $('#content h2')?.textContent || '三维展厅')
  $('.close').focus({ preventScroll: true })
}
function detail(i) {
  visit(detail, i)
  const r = records[i],
    [t, title, when, file, body, src, n, next] = r
  const note = t === 2 ? '依据公开报道整理 · 题签为项目设计，无原件影印' : '三维重建 · ' + names[i]
  display(
    `<div class="detail"><div class="visual">${visual(r)}<div class="legend">${names[i]} · ${types[t]}</div></div><article><div class="kicker">${when}</div><h2>${title}</h2><p>${body.replace('|', '</p><p>')}</p><small>${note}<br>${source(src)}${t === 3 && src !== 2 ? '<br>' + source(2) : ''}</small><button class="primary" onclick="room(${n},${i})">前往 · ${shots[links[i][0] - 1].title}　↗</button>${connections[i].map((id) => `<button class="toBoard" onclick="openBoard('${id}')">关联展文 · ${esc(boardById.get(id).title)}　↗</button>`).join('')}<button class="more" onclick="detail(${next})">下一条　${records[next][1]} →</button></article></div>`,
  )
}
