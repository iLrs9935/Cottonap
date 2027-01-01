import { chromium } from 'playwright-core'
import { spawn } from 'node:child_process'
import readline from 'node:readline'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
const fixture = process.argv.includes('--fixtures')
const server = spawn(
  resolve('../.venv/Scripts/python.exe'),
  ['-u', '-m', 'tests.bridge', ...(fixture ? ['--fixtures'] : [])],
  {
    cwd: '..',
    env: { ...process.env, PYTHONUTF8: '1' },
  },
)
const callbacks = new Map()
let seq = 0
server.stderr.pipe(process.stderr)
readline.createInterface({ input: server.stdout }).on('line', (line) => {
  const [id, data] = JSON.parse(line)
  if (!data.ok) console.error('Bridge error', data.error)
  callbacks.get(id)(data)
  callbacks.delete(id)
})
const browser = await chromium.launch({ channel: 'msedge', headless: true })
try {
  const page = await browser.newPage({ viewport: { width: 1190, height: 790 } })
  page.on('pageerror', (e) => console.error(e))
  await page.exposeFunction(
    'dispatch',
    (m, a) =>
      new Promise((r) => {
        callbacks.set(++seq, r)
        server.stdin.write(JSON.stringify([seq, m, a]) + '\n')
      }),
  )
  await page.addInitScript(() => (window.pywebview = { api: { call: window.dispatch } }))
  page.on('console', (msg) => {
    if (msg.type() === 'error' && !msg.text().startsWith('Failed to load resource')) console.error(msg.text())
  })
  await page.goto(pathToFileURL(resolve('index.html')).href)
  const shot = (name) => page.screenshot({ path: '../' + name + '.png', animations: 'disabled' })
  const btn = (name) => page.getByRole('button', { name, exact: true })
  await btn('选择游戏实例').waitFor()
  await btn('选择游戏实例').click()
  await btn('新建实例').click()
  await page.locator('form input').first().fill('CF 临时实例')
  await btn('创建实例').click()
  await page.locator('.chooseGame').filter({ hasText: 'CF 临时实例' }).waitFor()
  await btn('下载中心').click()
  await btn('Mod').click()
  await btn('CurseForge').click()
  if (!fixture) {
    await page.locator('.search input').fill('Waystones')
    await page.locator('.project').filter({ hasText: 'Waystones' }).first().click()
    await page.locator('.plan .row').filter({ hasText: 'Balm' }).first().waitFor({ timeout: 90000 })
    await shot('cf-mod')
    await btn('一键安装').click()
    await btn('下载任务').click()
    await page
      .getByText(/已安装或启用 2 个模组/)
      .first()
      .waitFor({ timeout: 90000 })
    await btn('下载中心').click()
    await btn('Mod').click()
    await btn('模组管理').click()
    await page.locator('.modRow').filter({ hasText: 'Balm' }).getByRole('switch').click()
    await page.locator('.toggle[aria-checked=false]').waitFor()
    await page
      .getByRole('checkbox', { name: /选择 Waystones/i })
      .first()
      .check()
    await btn('补齐前置').click()
    await page.getByText('重新启用', { exact: true }).waitFor({ timeout: 90000 })
    await btn('一键安装').click()
    await page.locator('.toggle[aria-checked=false]').waitFor({ state: 'detached' })
    await page.setViewportSize({ width: 940, height: 630 })
    await btn('整合包').click()
    await page.locator('.search input').fill('All the Mods 10')
    await page.locator('.project').filter({ hasText: 'All the Mods 10' }).first().waitFor()
    await page.waitForTimeout(900)
    await shot('cf-pack')
    await page.locator('.search input').fill('1410627')
    await page
      .locator('.project')
      .filter({ hasText: /Easy Mojo/i })
      .first()
      .click()
    const select = page.locator('[role=dialog] select').first()
    await select.selectOption('7371057')
    await btn('下载并安装').click()
    await btn('下载任务').click()
    await page
      .getByText(/已创建独立实例 · Automojomodpack/)
      .first()
      .waitFor({ timeout: 120000 })
    await btn('设置').click()
    await page.locator('.memoryCard').waitFor()
    await page.getByText(/整合包建议 1128 MB/).waitFor()
    await shot('cf-settings')
  } else {
    await page.locator('.project').filter({ hasText: 'Lighthouse' }).first().click()
    await page.locator('.plan .row').first().waitFor()
    assert.equal(await page.locator('.plan .row').count(), 3)
    await shot('cf-plan-fixture')
    await btn('一键安装').click()
    await btn('下载任务').click()
    await page
      .getByText(/已安装或启用 3 个模组/)
      .first()
      .waitFor()
    await btn('下载中心').click()
    await btn('Mod').click()
    await btn('模组管理').click()
    await page.locator('.modRow').filter({ hasText: 'Kernel Base' }).getByRole('switch').click()
    await page.locator('.toggle[aria-checked=false]').waitFor()
    await page.locator('.modRow').filter({ hasText: 'Lighthouse' }).locator('.modTitle').click()
    await btn('检查并补齐前置').click()
    await page.getByText('重新启用', { exact: true }).waitFor()
    await btn('一键安装').click()
    await page.locator('.toggle[aria-checked=false]').waitFor({ state: 'detached' })
    await page.locator('.modRow').filter({ hasText: 'Kernel Base' }).getByRole('switch').click()
    await page.locator('.toggle[aria-checked=false]').waitFor()
    await page.getByRole('checkbox', { name: '选择 Lighthouse' }).check()
    await page.getByRole('checkbox', { name: '选择 Sea Library' }).check()
    await btn('补齐前置').click()
    await page.getByText('重新启用', { exact: true }).waitFor()
    assert.equal(await page.locator('.plan .row').count(), 3)
    await btn('一键安装').click()
    await page.locator('.toggle[aria-checked=false]').waitFor({ state: 'detached' })
    await btn('整合包').click()
    await page.locator('.project').filter({ hasText: 'Island Camp' }).first().click()
    await btn('下载并安装').click()
    await btn('下载任务').click()
    await page.getByText('已创建独立实例 · Island Camp').first().waitFor()
    await btn('游戏主页').click()
    await page.locator('.chooseGame').filter({ hasText: 'Island Camp' }).waitFor()
  }
  console.log(
    'PASS CurseForge ' +
      (fixture
        ? 'mock API download, repair, and pack'
        : 'live MCIM search, Waystones + Balm, dependency repair and pack'),
  )
} finally {
  await browser.close()
  server.stdin.end()
}
