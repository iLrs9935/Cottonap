import { chromium } from 'playwright-core'
import { spawn } from 'node:child_process'
import readline from 'node:readline'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
const memoryOnly = process.argv.includes('--memory')
const dictionaryOnly = process.argv.includes('--dictionary')
const server = spawn(
  resolve('../.venv/Scripts/python.exe'),
  [
    '-u',
    '-m',
    'tests.bridge',
    ...(memoryOnly ? ['--memory'] : []),
    ...(dictionaryOnly ? ['--dictionary'] : []),
  ],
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
  await page.goto(pathToFileURL(resolve('index.html')).href)
  const shot = (name) => page.screenshot({ path: '../' + name + '.png', animations: 'disabled' })
  const btn = (name) => page.getByRole('button', { name, exact: true })
  await btn('选择游戏实例').waitFor()
  if (dictionaryOnly) {
    await btn('设置').click()
    await btn('下载与镜像').click()
    const names = page.locator('.dictionary')
    await page.setViewportSize({ width: 1190, height: 1060 })
    await names.getByText(/[\d,]+ 个模组 · [\d,]+ 个整合包/).waitFor({ timeout: 45000 })
    const stamp = names.getByText(/最近同步/)
    await stamp.waitFor({ timeout: 45000 })
    const first = await stamp.innerText()
    await page.waitForTimeout(1050)
    await btn('立即更新').click()
    await page.waitForFunction(
      (text) => {
        const latest = document.querySelector('.dictionaryAuto span:last-child')?.textContent
        return latest?.includes('最近同步') && latest !== text
      },
      first,
      { timeout: 45000 },
    )
    console.log(await names.innerText())
    assert.equal(await names.locator('.warning').count(), 0)
    await page
      .locator('.downloadPrefs')
      .last()
      .evaluate((el) => el.scrollIntoView({ block: 'start' }))
    await shot('Cottonap-dictionary')
    await page.setViewportSize({ width: 940, height: 630 })
    await names.evaluate((el) => el.scrollIntoView({ block: 'center' }))
    assert.equal(await names.evaluate((el) => el.scrollWidth > el.clientWidth + 1), false)
    await shot('Cottonap-dictionary-small')
    await page.setViewportSize({ width: 1190, height: 790 })
    await btn('下载中心').click()
    await btn('Mod').click()
    await page.locator('.search input').fill('末影接口')
    const hit = page
      .locator('.project')
      .filter({ hasText: /末影接口 · Ender IO/i })
      .first()
    await hit.waitFor({ timeout: 30000 })
    await page
      .waitForFunction(
        () => [...document.querySelectorAll('.project img')].slice(0, 6).every((i) => i.complete),
        null,
        { timeout: 6500 },
      )
      .catch(() => {})
    await shot('Cottonap-enderio')
    console.log('PASS', (await hit.innerText()).slice(0, 108))
    await btn('整合包').click()
    await btn('CurseForge').click()
    await page.locator('.search input').fill('格雷科技新视野')
    const cf = page.locator('.project').first()
    await cf.filter({ hasText: /格雷科技：新视野 · GT New Horizons/i }).waitFor({ timeout: 30000 })
    await page
      .waitForFunction(
        () => [...document.querySelectorAll('.project img')].slice(0, 2).every((i) => i.complete),
        null,
        { timeout: 6500 },
      )
      .catch(() => {})
    console.log('PASS', (await cf.innerText()).slice(0, 100))
    await shot('Cottonap-gt')
  } else {
    if (memoryOnly) {
      await btn('下载任务').click()
      await page.locator('.gpuReport').filter({ hasText: '48.0 MiB' }).waitFor()
      await page.locator('.shaderReport').filter({ hasText: 'Java 堆 160 MB → 38 MB' }).waitFor()
      await page.setViewportSize({ width: 940, height: 630 })
    } else {
      await shot('home')
      await btn('下载中心').click()
      await btn('Mod').click()
      await btn('模组管理').click()
      await page.locator('.modRow').first().waitFor()
      await shot('mods')
      await btn('游戏主页').click()
      await btn('选择游戏实例').click()
      await btn('新建实例').click()
      await page.locator('form input').first().fill('测试实例')
      await btn('创建实例').click()
      await page.locator('.chooseGame').filter({ hasText: '测试实例' }).waitFor()
      await btn('下载中心').click()
      await btn('Mod').click()
      await page.locator('.search input').fill('iris')
      await page.locator('.project').filter({ hasText: 'Iris Shaders' }).first().waitFor()
      await page.waitForTimeout(700)
      await shot('search')
      await page.locator('.project').filter({ hasText: 'Iris Shaders' }).first().click()
      await page.locator('.plan').waitFor()
      await shot('plan')
      await btn('一键安装').click()
      await btn('下载任务').click()
      await page
        .getByText(/已安装或启用 2 个模组/)
        .first()
        .waitFor({ timeout: 90000 })
      await btn('下载中心').click()
      await btn('Mod').click()
      await btn('模组管理').click()
      await page.locator('.modRow').first().waitFor()
      assert.equal(await page.locator('.modRow').count(), 2)
      await btn('复制当前预设').click()
      await btn('确定').click()
      await page.locator('[role=dialog]').waitFor({ state: 'detached' })
      await page.getByRole('switch').first().click()
      await page.locator('.toggle[aria-checked=false]').waitFor()
      await page.locator('.presetBar select').selectOption({ label: '默认预设' })
      await page.locator('.toggle[aria-checked=false]').waitFor({ state: 'detached' })
      await page.setViewportSize({ width: 940, height: 630 })
      await btn('整合包').click()
      await page.locator('.project').first().waitFor()
      await page.waitForTimeout(2800)
      await shot('pack')
    }
    await btn('设置').click()
    const auto = page.getByRole('switch', { name: '自动分配内存' })
    const slider = page.getByRole('slider', { name: '最大内存' })
    const cleanup = page.getByRole('switch', { name: '开启光影时自动清理内存' })
    const vram = page.getByRole('switch', { name: '光影显存自动清理' })
    await auto.waitFor()
    assert.equal(await vram.getAttribute('aria-checked'), 'true')
    assert.equal(await cleanup.getAttribute('aria-checked'), 'true')
    await shot(memoryOnly ? 'shader-settings' : 'settings')
    assert.equal(await auto.getAttribute('aria-checked'), 'true')
    await vram.click()
    await cleanup.click()
    await auto.click()
    await slider.fill('5120')
    await btn('保存设置').click()
    await page.getByText('设置已保存').waitFor()
    await btn('游戏主页').click()
    await btn('选择游戏实例').click()
    await page.getByText('上限 5 GB').waitFor()
    await page.keyboard.press('Escape')
    await btn('设置').click()
    assert.equal(await slider.inputValue(), '5120')
    assert.equal(await cleanup.getAttribute('aria-checked'), 'false')
    assert.equal(await vram.getAttribute('aria-checked'), 'false')
    await vram.click()
    await cleanup.click()
    await auto.click()
    await btn('保存设置').click()
    await page.getByText('设置已保存').waitFor()
    await btn('游戏主页').click()
    await btn('选择游戏实例').click()
    await page.locator('.meta').filter({ hasText: '自动' }).waitFor()
    await page.keyboard.press('Escape')
    console.log(
      memoryOnly
        ? 'PASS shader memory switch, persistence and sample job report'
        : 'PASS local scan, new instance, online install, preset isolation, auto and manual memory, desktop layout',
    )
  }
  await page.close()
} finally {
  server.stdin.end()
  await browser.close()
}
