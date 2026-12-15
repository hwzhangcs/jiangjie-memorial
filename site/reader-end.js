const links = [
  [3, 24, 28, 4],
  [8, 10, 22],
  [26, 2, 20, 29],
  [16, 15, 35, 23],
  [10, 22, 8, 9],
  [41, 42, 39, 40, 43, 44, 45, 46, 19, 6],
  [22, 10, 12],
  [7, 8, 11, 34],
  [37, 38, 20, 5, 17],
  [2, 1, 21, 27],
  [31, 32, 33, 18, 30],
  [13, 14, 36, 25],
]
const picture = (v) => 'images/' + v + '.webp'
let api,
  generation = 0
function stopRoom() {
  generation++
  api?.detach()
}
const gates = [
  [3, 0, '院中立像'],
  [7, 7, '江姐纪念展厅'],
  [13, 11, '川大英烈事迹展厅'],
  [15, 3, '女生寝室'],
  [2, 9, '门楼'],
]
function roam(v = 3) {
  const i = gates.find((g) => g[0] === v)?.[1] ?? (v === 16 ? 3 : v === 31 ? 10 : 2)
  room(0, i, v)
}
function room(n, i, start, interactive = false, selected, resume) {
  i ??= 9
  visit(room, n, i, start, interactive, selected, resume)
  const list = links[i]
  display(
    `<div id="space"><div class="modebar"><strong>${names[i]}</strong><div id="options"></div><button id="read" onclick="detail(${i})">读档案 ↗</button></div><div id="screen"></div><div id="angles">${list.map((v) => `<button data-view="${v}" onclick="focusView(${v},!!document.querySelector('#screen canvas'))"><img alt="" src="thumb/${v}.webp">${shots[v - 1].title}</button>`).join('')}<button id="nextStop" onclick="room(0,${records[i][7]})">下一站 · ${names[records[i][7]]} →</button></div></div>`,
  )
  focusView(start || selected || list[0], interactive || !!start, !!start, resume)
}
async function focusView(v, live = false, walking = false, resume) {
  if (walking && (v === 1 || v === 21)) v = 3
  const bar = $('#angles')
  if (walking) {
    if (!bar.dataset.original) bar.dataset.original = bar.innerHTML
    bar.innerHTML = gates
      .map(
        ([id, i, title]) =>
          `<button data-view="${id}" onclick="focusView(${id},true,true)"><img alt="" src="thumb/${id}.webp">${title}</button>`,
      )
      .join('')
    $('#read').textContent = '读档案 ↗'
    $('#read').onclick = () => {
      const i = Number($('#screen').dataset.archive || 0)
      current = [room, 0, i, v, false, undefined, api?.snapshot?.()]
      detail(i)
    }
  } else if (bar.dataset.original) {
    return room(0, gates.find((g) => g[0] === v)?.[1] ?? 0, undefined, live, v)
  }
  $('#space').classList.toggle('walking', walking)
  stopRoom()
  const ticket = generation,
    shot = shots[v - 1]
  $('#options').innerHTML = ['模型预览', '交互探索', '自由漫步']
    .map(
      (s, k) =>
        `<button aria-pressed="${k === (walking ? 2 : live ? 1 : 0)}" onclick="focusView(${v},${!!k},${k === 2})">${s}</button>`,
    )
    .join('')
  for (const b of document.querySelectorAll('#angles [data-view]'))
    b.setAttribute('aria-pressed', Number(b.dataset.view) === v)
  const screen = $('#screen')
  screen.innerHTML = `<img src="${picture(v)}" alt="${shot.title}"><div class="shot"><small>四川大学　 /　 三维重建</small><h2>${shot.title}</h2></div><button id="enter" onclick="focusView(${v},true)">进入三维场景　↗</button>`
  if (!live) return
  $('#enter').remove()
  const info = document.createElement('span')
  info.className = walking ? 'status loading' : 'status'
  info.textContent = walking ? '正在打开院落与展厅…' : '正在加载当前场景…'
  screen.append(info)
  try {
    api = await import('./scene.js?v=guide2')
    if (ticket !== generation) return
    await api.mount(screen, shot, info, walking, resume)
  } catch (e) {
    if (ticket === generation) {
      info.classList.remove('loading')
      console.warn(e)
      info.textContent = '三维加载失败，已保留模型预览。点击「交互探索」重试。'
    }
  }
}
function about() {
  visit(about)
  display(
    `<article class="about"><div class="meta">四川大学计算机学院　 /　 2024 级团支部</div><h2>薪火“智”传</h2><p>我们团支部获评了“江姐班”。十二名同学一起参加了“薪火‘智’传”活动，整理江姐在川大的求学故事。</p><p>从一尊立像读到入学记录，从女生院走进寝室。选择一个场景，拖动视角，看看文字记录中的地方。</p><h3>编目与来源</h3><p>史料摘编依据公开报道整理。页面中的空间画面来自项目三维重建，题签由项目制作。展柜场景用于说明陈列环境，不能据此认定具体档案原件。</p><small>${sources.map((_, i) => source(i)).join('<br>')}<br>学生实践作品，展陈与相关资料权利归原权利人所有。</small></article>`,
  )
}
modal.onclose = () => {
  if (!modal.open) {
    stopRoom()
    trail = []
    current = null
  }
}
modal.onclick = (e) => {
  if (e.target === modal) modal.close()
}
$('input').oninput = render
slide(0)
render()
