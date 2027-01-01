import { chromium } from 'playwright-core'
import { spawn } from 'node:child_process'
import readline from 'node:readline'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'

const server = spawn(resolve('../.venv/Scripts/python.exe'), ['-u', '-m', 'tests.bridge', '--features'], {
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
  const errors = [],
    requests = []
  page.on('pageerror', (e) => {
    console.error(e)
    errors.push(e)
  })
  page.setDefaultTimeout(8500)
  await page.exposeFunction(
    'dispatch',
    (m, a) =>
      new Promise((r) => {
        if (['search', 'versions', 'plan'].includes(m)) requests.push({ m, ...a })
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
  await btn('下载中心').click()
  await page.locator('.modFilters').waitFor()
  assert.equal(await btn('原版游戏').count(), 0)
  assert.equal(await page.locator('.downloadNav .navGroup button').count(), 6)
  await check()
  await shot('Cottonap-center')
  for (const n of ['Mod', '整合包', '资源包', '光影包', '数据包', '地图']) {
    await btn(n).click()
    await page.locator('.filters input').first().waitFor()
    await check()
    if (n === 'Mod') {
      const mc = page.getByRole('combobox', { name: '游戏版本', exact: true })
      const loader = page.getByRole('combobox', { name: '模组加载器' })
      assert.equal(await mc.inputValue(), '1.21.1')
      assert.equal(await loader.inputValue(), 'neoforge')
      await page.locator('.filterVersion option[value="1.20.1"]').waitFor({ state: 'attached' })
      await mc.selectOption('1.20.1')
      for (const choice of ['forge', 'quilt', 'fabric']) await loader.selectOption(choice)
      for (const provider of ['Modrinth', 'CurseForge']) {
        await btn(provider).click()
        await page.locator('.project').first().click()
        await btn('新建匹配实例').waitFor()
        assert.equal(await btn('一键安装').count(), 0)
        assert.equal(
          requests.some((r) => r.m === 'plan'),
          false,
        )
        for (const method of ['search', 'versions']) {
          const req = requests.findLast((r) => r.m === method)
          assert.deepEqual([req.source, req.mc, req.loader], [provider.toLowerCase(), '1.20.1', 'fabric'])
        }
        await btn('新建匹配实例').click()
        assert.deepEqual(
          await page.locator('.modal select').evaluateAll((items) => items.map((i) => i.value)),
          ['1.20.1', 'fabric'],
        )
        await btn('取消').click()
      }
      await shot('Cottonap-filter')
      await btn('跟随当前实例').click()
      assert.equal(await mc.inputValue(), '1.21.1')
      assert.equal(await loader.inputValue(), 'neoforge')
      await btn('Modrinth').click()
    }
    if (!['Mod', '整合包'].includes(n)) {
      await page.locator('.project').first().click()
      const download = btn('下载并安装')
      await page.locator('.modal select').first().waitFor()
      if (n === '数据包') {
        assert.equal(await download.isEnabled(), false)
        await page.locator('.modal select').nth(1).selectOption('Meadow')
      }
      assert.equal(await download.isEnabled(), true)
      await btn('取消').click()
    }
  }
  await btn('游戏主页').click()
  await btn('角色外观').click()
  await btn('选择 PNG').click()
  await btn('查看背面').click()
  await btn('查看正面').click()
  await btn('选择棉棉皮肤').click()
  await page.locator('.skinGrid select').selectOption('slim')
  await btn('应用本地皮肤').click()
  await page.getByText('外观设置已保存').waitFor()
  await btn('LittleSkin').click()
  await page.locator('.skinSource b').filter({ hasText: 'LocalSkin' }).waitFor()
  await btn('LittleSkin 优先').click()
  await page.locator('.skinSource b').filter({ hasText: 'LittleSkin' }).waitFor()
  await btn('YSM').click()
  const show = page.getByRole('switch', { name: '显示自己的模型' })
  assert.equal(await show.getAttribute('aria-checked'), 'true')
  await show.click()
  await btn('保存模型设置').click()
  await page
    .locator('.toast')
    .click()
    .catch(() => {})
  await check()
  await page.locator('.scroll').evaluate((el) => (el.scrollTop = 0))
  await shot('Cottonap-ysm')
  await btn('设置').click()
  await btn('语言与更新').click()
  await check()
  await shot('Cottonap-update')
  await btn('English').click()
  await btn('Save settings').click()
  await page.locator('html[lang="en"]').waitFor()
  await page.setViewportSize({ width: 940, height: 630 })
  const review = async (name) => {
    await page.waitForTimeout(210)
    await page.locator('.toast').evaluateAll((items) => items.forEach((el) => el.click()))
    const view = await page.evaluate(() => ({
      overflow: [
        ...document.querySelectorAll(
          '.app,aside,.scroll,.content,header,.heroControls,.settingsTabs,.settings,.row,.downloadNav,.filters',
        ),
      ]
        .filter((el) => el.scrollWidth > el.clientWidth + 2)
        .map((el) => el.tagName + ':' + el.className + ' ' + el.scrollWidth + '/' + el.clientWidth),
      left: document.body.innerText
        .split('\n')
        .filter((s) => /[\u4e00-\u9fff]/.test(s))
        .slice(0, 8),
    }))
    if (view.overflow.length || view.left.length) console.log(name, view)
    await shot('Cottonap-' + name)
    await check()
  }
  await review('settings-EN')
  for (const name of ['Memory & shaders', 'Downloads', 'Account & Java', 'CurseForge']) {
    await page.locator('.settingsTabs').getByRole('button', { name, exact: true }).click()
    await review('settings-EN-' + name)
  }
  await btn('Home').click()
  await review('home-EN')
  await btn('Appearance').click()
  await btn('Choose PNG').waitFor()
  await review('skin-EN')
  await btn('LittleSkin').click()
  await review('csl-EN')
  await btn('YSM').click()
  assert.equal(
    await page.getByRole('switch', { name: 'Show my model' }).getAttribute('aria-checked'),
    'false',
  )
  await review('ysm-EN')
  await btn('Screenshots').click()
  await review('screens-EN')
  await btn('Downloads').click()
  await review('center-EN')
  await btn('Mod').click()
  await page.getByRole('combobox', { name: 'Mod loader' }).selectOption('forge')
  await review('filter-EN')
  await btn('Manage mods').click()
  await page.locator('.modRow').first().waitFor()
  await review('mods-EN')
  await btn('Home').click()
  await btn('Settings').click()
  await btn('Language & updates').click()
  await btn('简体中文').click()
  await page.locator('.settingsFoot .primary').click()
  await btn('游戏主页').click()
  await btn('角色外观').click()
  await page.setViewportSize({ width: 1190, height: 790 })
  await btn('选择 PNG').waitFor()
  await page.locator('.toast').evaluateAll((items) => items.forEach((el) => el.click()))
  await check()
  await page.mouse.move(0, 0)
  await page.waitForTimeout(180)
  await shot('Cottonap-appearance')
  await btn('下载中心').click()
  await btn('Mod').click()
  await page.locator('.filterVersion select').selectOption('1.20.1')
  await page.locator('.filterLoader select').selectOption('fabric')
  await page.locator('.project').first().click()
  await btn('新建匹配实例').click()
  assert.equal(await page.locator('.modal option[value=vanilla]').count(), 0)
  await page.locator('.modal input').first().fill('Fabric Test')
  await btn('创建实例').click()
  await page.locator('.plan .row').first().waitFor()
  assert.equal(await btn('一键安装').isEnabled(), true)
  assert.equal(requests.filter((r) => r.m === 'plan').length, 1)
  await page.locator('.modal footer').getByText('关闭', { exact: true }).click()
  await page.locator('.switcher select').selectOption({ label: 'Cottonap Test' })
  await page.waitForFunction(() => document.querySelector('.filterLoader select')?.value === 'neoforge')
  await page.locator('.filterVersion select').selectOption('1.20.1')
  await page.locator('.filterLoader select').selectOption('fabric')
  await page.locator('.project').first().click()
  await page.locator('.compatNote button').filter({ hasText: 'Fabric Test' }).click()
  await page.locator('.plan .row').first().waitFor()
  assert.equal(requests.filter((r) => r.m === 'plan').length, 2)
  assert.deepEqual(errors, [])
  console.log(
    'PASS six download categories, mod filters, matching instances, world selection, local skin, LittleSkin priority, YSM, persistent settings, English and Chinese.',
  )
} finally {
  server.stdin.end()
  await browser.close()
}
