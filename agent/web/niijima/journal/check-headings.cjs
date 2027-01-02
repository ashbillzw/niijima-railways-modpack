// 在已打开的 Playwright 页面运行。首页的 reader 传 page.frameLocator('#map')。
const assert = require('node:assert/strict')

module.exports = async function checkHeadings(page, reader = page, linked = false) {
  const articles = reader.locator('.journal > .edition')
  await articles.first().waitFor({state: 'attached'})
  const checked = []
  for (const article of await articles.all()) {
    const id = await article.getAttribute('id')
    const h1 = article.locator('.edition-heading > h1')
    const link = h1.locator('a')
    assert.equal(await link.count(), Number(linked), id)
    if (linked) {
      const path = await link.evaluate(a => decodeURIComponent(new URL(a.href).pathname))
      assert.equal(path, '/v3/journal/' + id.slice('issue-'.length) + '/', id)
    }
    for (const bar of ['.cover', '.mini-cover']) {
      const url = new URL(await article.locator(bar + ' .edition-name').evaluate(a => a.href))
      assert.equal(decodeURIComponent(url.pathname + url.hash), '/v3/journal/#' + id, id)
    }
    assert.equal(await h1.textContent(), await article.locator('.mini-cover strong').textContent(), id)
    const title = linked ? link : h1
    const decoration = () => title.evaluate(a => getComputedStyle(a).textDecorationLine)
    // 首页显示器缩放了 iframe，按实际显示尺寸换算标题中心。
    await title.scrollIntoViewIfNeeded()
    const [x, y] = await title.evaluate(a => {
      const r = a.getClientRects()[0], f = window.frameElement?.getBoundingClientRect()
      const x = r.left + r.width / 2, y = r.top + r.height / 2
      return f ? [f.left + x * f.width / innerWidth, f.top + y * f.height / innerHeight] : [x, y]
    })
    await page.mouse.move(x, y)
    assert.equal(await title.evaluate(a => a.matches(':hover')), true, id + ' hit')
    assert.equal(await decoration(), linked ? 'underline' : 'none', id + ' hover')
    await page.mouse.move(0, 0)
    assert.equal(await decoration(), 'none', id + ' mouseleave')
    checked.push(id)
  }
  return checked
}
