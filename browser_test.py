"""Optional: pip install playwright; playwright install chromium; python browser_test.py."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
txt=(root/'results.json').read_text()
if 'first_scored_date' in txt:n,needle,count,file=90,'2024-12-31',1,'backtest.csv'
elif 'net_present_value_usd' in txt:n,needle,count,file=4,'steepener',1,'scenarios.csv'
else:n,needle,count,file=4,'75%',1,'offset_scenarios.csv'
runs=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),args=['--no-sandbox'])
    for w,h in [(1280,800),(390,844)]:
        pg=b.new_page(viewport={'width':w,'height':h});errors=[]
        pg.on('pageerror',lambda e:errors.append(str(e)))
        pg.goto((root/'index.html').as_uri())
        assert pg.locator('#body tr').count()==n
        assert pg.locator('svg polyline').count()>=2
        assert pg.evaluate('document.documentElement.scrollWidth===innerWidth')
        pg.locator('#filter').fill(needle)
        assert pg.locator('#body tr').count()==count
        with pg.expect_download() as d:pg.get_by_text('Download CSV',exact=True).click()
        assert d.value.suggested_filename==file
        assert not errors
        runs.append({'width':w,'height':h,'chart_filter_and_download':'passed','rows':n});pg.close()
    (root/'browser_receipt.json').write_text(json.dumps({'browser':b.version,'checks':runs},indent=2)+'\n')
    b.close()
