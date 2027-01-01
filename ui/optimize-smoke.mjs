import { chromium } from 'playwright-core'
import { spawn } from 'node:child_process'
import readline from 'node:readline'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'

const server = spawn(resolve('../.venv/Scripts/python.exe'), ['-u', '-m', 'tests.bridge', '--optimize'], {
  cwd: '..',
  env: { ...process.env, PYTHONUTF8: '1' },
})
const callbacks = new Map()
let seq = 0
server.stderr.pipe(process.stderr)
readline.createInterface({ input: server.stdout }).on('line', (line) => {
  const [id, data] = JSON.parse(line)
  callbacks.get(id)(data)
  callbacks.delete(id)
})
const browser = await chromium.launch({ channel: 'msedge', headless: true })
try {
  const page = await browser.newPage({ viewport: { width: 1190, height: 790 } })
  const errors = []
  page.on('pageerror', (e) => errors.push(e))
  page.setDefaultTimeout(8500)
  await page.exposeFunction(
    'dispatch',
    (m, a) =>
      new Promise((r) => {
        callbacks.set(++seq, r)
        server.stdin.write(JSON.stringify([seq, m, a]) + '\n')
      }),
  )
  await page.addInitScript(() => (window.pywebview = { api: { call: window.dispatch } }))
  await page.goto(pathToFileURL(resolve('index.html')).href)
  const shot = (name) => page.screenshot({ path: '../' + name + '.png', animations: 'disabled' })
  const btn = (name) => page.getByRole('button', { name, exact: true })
  await btn('选择游戏实例').waitFor()
  const check = async () =>
    assert.equal(
      await page.evaluate(() =>
        [...document.querySelectorAll('.app,aside,.scroll,.content')].some(
          (el) => el.scrollWidth > el.clientWidth + 1,
        ),
      ),
      false,
    )
  await page.evaluate(() => Promise.all([...document.images].map((i) => i.decode())))
  await check()
  assert.equal(await page.locator('.welcome').textContent(), '欢迎回家，棉棉已经等你很久了。')
  assert.equal(await page.title(), 'Cottonap · 棉眠')
  await shot('Cottonap-home')
  await page.setViewportSize({ width: 940, height: 630 })
  await check()
  await shot('Cottonap-home-940')
  const tabby = btn('摸摸小猫')
  await tabby.focus()
  await page.keyboard.press('Enter')
  await tabby.locator('svg').waitFor()
  await tabby.locator('svg').waitFor({ state: 'detached' })
  await page.setViewportSize({ width: 1190, height: 790 })
  await btn('选择游戏实例').click()
  await page.locator('.instance').first().waitFor()
  assert.equal(await page.locator('.instance').count(), 3)
  await shot('Cottonap-instances')
  await page.getByTitle('切换到 星野漫游').click()
  await btn('选择游戏实例').filter({ hasText: '星野漫游' }).click()
  await page.getByTitle('切换到 暮光群岛').click()
  await page.locator('.chooseGame').filter({ hasText: '暮光群岛' }).waitFor()
  await btn('游戏截图').click()
  const cards = page.locator('.shotCard')
  await cards.nth(1).locator('img').waitFor()
  assert.equal(await cards.count(), 2)
  await check()
  await shot('Cottonap-album')
  await cards.first().click()
  const viewer = page.locator('.shotViewer')
  await viewer.locator('img').waitFor()
  const first = await viewer.locator('img').getAttribute('alt')
  assert.equal(await btn('上一张').isDisabled(), true)
  await page.keyboard.press('ArrowRight')
  await btn('上一张').waitFor()
  await viewer.getByText('2 / 2', { exact: true }).waitFor()
  await viewer.locator('img').waitFor()
  assert.notEqual(await viewer.locator('img').getAttribute('alt'), first)
  await page.setViewportSize({ width: 940, height: 630 })
  await check()
  await page.keyboard.press('ArrowLeft')
  await viewer.getByText('1 / 2', { exact: true }).waitFor()
  await viewer.locator('img').waitFor()
  assert.equal(await viewer.locator('img').getAttribute('alt'), first)
  await shot('Cottonap-viewer')
  await page.keyboard.press('Escape')
  await viewer.waitFor({ state: 'detached' })
  await page.locator('.switcher select').selectOption({ label: '星野漫游' })
  await page.getByText('这个实例还没有截图').waitFor()
  assert.equal(await cards.count(), 0)
  await btn('刷新截图').click()
  await page.locator('.switcher select').selectOption({ label: '远山的回响' })
  await page.getByText('13 张截图').waitFor()
  assert.equal(await cards.count(), 12)
  await btn('下一页').click()
  await page.getByText('2 / 2', { exact: true }).waitFor()
  assert.equal(await cards.count(), 1)
  await cards.first().click()
  await btn('上一张').click()
  await viewer.getByText('12 / 13', { exact: true }).waitFor()
  await page.keyboard.press('Escape')
  assert.equal(await cards.count(), 12)
  await page.getByText('1 / 2', { exact: true }).waitFor()
  await check()
  await page.locator('.switcher select').selectOption({ label: '暮光群岛' })
  await cards.nth(1).locator('img').waitFor()
  await page.setViewportSize({ width: 1190, height: 790 })
  console.log(
    'PASS new name, welcome, switcher, screenshot previews, arrow keys, page turn, Escape and empty gallery',
  )
  await btn('自动优化').click()
  await page.getByText('已启用 7 个优化模组').waitFor()
  const install = page.getByRole('button', { name: /一键安装/ })
  await install.waitFor()
  await check()
  await shot('Cottonap-optimize')
  await page.setViewportSize({ width: 940, height: 630 })
  await check()
  await shot('Cottonap-compact')
  const toggle = page.getByRole('checkbox', { name: '安装 Dynamic FPS' })
  await toggle.uncheck()
  assert.equal(await install.isEnabled(), false)
  await toggle.check()
  await page.locator('.switcher select').selectOption({ label: '星野漫游' })
  await page.getByText(/原版实例不支持/).waitFor()
  assert.equal(await install.count(), 0)
  await page.locator('.switcher select').selectOption({ label: '暮光群岛' })
  await install.click()
  await page.getByText('已启用 8 个优化模组').waitFor()
  assert.equal(await install.count(), 0)
  await btn('下载中心').click()
  await btn('Mod').click()
  await btn('模组管理').click()
  await page.locator('.search input').fill('动态帧率')
  await page.locator('.modRow').filter({ hasText: 'Dynamic FPS' }).waitFor()
  await check()
  await btn('设置').click()
  await btn('下载与镜像').click()
  await page.locator('.toast').evaluateAll((items) => items.forEach((el) => el.click()))
  await page.setViewportSize({ width: 1190, height: 900 })
  await shot('Cottonap-downloads')
  await page.setViewportSize({ width: 940, height: 630 })
  await page.locator('input[aria-label="最大下载线程数"]').fill('8')
  await page.locator('select[aria-label="社区资源来源"]').selectOption('mirror')
  await page.locator('select[aria-label="文件名格式"]').selectOption('chinese')
  const names = page.getByRole('switch', { name: '自动更新中文词库' })
  assert.equal(await names.getAttribute('aria-checked'), 'true')
  await names.click()
  await page.getByRole('switch', { name: '资源简介自动翻译为中文' }).click()
  await check()
  await btn('保存设置').click()
  await page.getByText('设置已保存').waitFor()
  await btn('游戏主页').click()
  await check()
  await btn('设置').click()
  await btn('下载与镜像').click()
  assert.equal(await page.locator('select[aria-label="社区资源来源"]').inputValue(), 'mirror')
  assert.equal(await page.locator('select[aria-label="文件名格式"]').inputValue(), 'chinese')
  assert.equal(
    await page.getByRole('switch', { name: '资源简介自动翻译为中文' }).getAttribute('aria-checked'),
    'false',
  )
  assert.equal(await names.getAttribute('aria-checked'), 'false')
  assert.deepEqual(errors, [])
  console.log(
    'PASS selected-instance optimization, install, localized local search, compact width and network preferences',
  )
} finally {
  server.stdin.end()
  await browser.close()
}
