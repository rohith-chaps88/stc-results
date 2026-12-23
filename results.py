"""Collect final STC totals from the visible ECA club filter, newest first."""
import re, json, urllib.robotparser, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

URL='https://easterncricket.au/results'
CLUB=re.compile(r'\bSTC\s+South\s+Camberwell\b',re.I)
def parse(text,url):
    s=' '.join(text.split())
    if not CLUB.search(s): return
    s=re.split('Scorecard on PlayHQ',s,flags=re.I)[0].strip()
    m=re.search(r'(?:\d{1,2}:\d\d\s*[ap]m\s+)?(.{1,130}?)\s*[·•]\s*(Round\s+\d+|(?:Semi |Grand |Preliminary |Qualifying )?Finals?)\s+(.+?)\s+(\d+)\s+v(?:s\.?)?\s+(.+?)\s+(\d+)(?:\s+(.+))?$',s,re.I)
    if not m:return
    grade,rnd,a,x,b,y,out=m.groups()
    if bool(CLUB.search(a))==bool(CLUB.search(b)):return
    if CLUB.search(b):a,b,x,y=b,a,y,x
    label='Final'
    out=(out or '').casefold()
    if out.startswith(a.casefold()+' won'):label='Won'
    elif out.startswith(b.casefold()+' won'):label='Lost'
    elif 'draw' in out:label='Draw'
    elif 'tied' in out:label='Tie'
    elif 'no result' in out:label='No result'
    p=urlparse(url)
    link=url if p.scheme=='https' and p.netloc in ['www.playhq.com','playhq.com'] else ''
    return dict(grade=grade,round=rnd,label=label,link=link,teams=[dict(name=a,score=x),dict(name=b,score=y)])

def collect(page):
    page.goto(URL,wait_until='domcontentloaded',timeout=45000)
    page.wait_for_function(r"""() => Array.from(document.querySelectorAll('select option')).some(o=>/STC\s+South\s+Camberwell/i.test(o.textContent))""",timeout=25000)
    for select in page.locator('select').all():
        opts=select.locator('option').all_text_contents()
        hit=next((i for i,o in enumerate(opts) if CLUB.search(o)),None)
        if hit is not None:
            select.select_option(index=hit)
            break
    else:raise RuntimeError('Club filter unavailable')
    page.locator('li.fx-game.fx-done .fx-team').filter(
        has_text=CLUB
    ).first.wait_for(state='visible', timeout=25000)
    # ECA renders adjacent team spans as "197vEast Doncaster".
    # Read structured fields instead of splitting the rendered line.
    rows = page.locator('li.fx-game.fx-done').evaluate_all(r"""cards => cards.map(card => {
        const grade = card.querySelector('.fx-grade')?.textContent.trim();
        const teams = Array.from(card.querySelectorAll('.fx-team'), team => {
            const runs = team.querySelector('.fx-sc')?.textContent.trim();
            if (!runs || !/^\d+$/.test(runs)) return null;
            const copy = team.cloneNode(true);
            copy.querySelector('.fx-sc').remove();
            return copy.textContent.trim() + ' ' + runs;
        });
        if (!grade || teams.length !== 2 || teams.includes(null)) return null;
        const outcome = card.querySelector('.fx-res')?.textContent.trim() || '';
        const link = card.querySelector('a.fx-card')?.href || '';
        return [[grade, teams[0], 'v', teams[1], outcome].join(' '), link];
    }).filter(Boolean)""")
    print(f'Found {len(rows)} scored matches after filtering.')
    games = []
    seen = set()
    for text, url in rows:
        game = parse(text, url)
        key = url or text
        if game and key not in seen:
            games.append(game)
            seen.add(key)
        if len(games) == 6:
            break
    if not games:
        raise RuntimeError('No STC matches parsed. Check the ECA grade and team fields.')
    return games

if __name__=='__main__':
    from playwright.sync_api import sync_playwright
    import urllib.error
    bot='STCResults'
    rules=urllib.robotparser.RobotFileParser()
    try:
        with urllib.request.urlopen('https://easterncricket.au/robots.txt', timeout=20) as r:
            rules.parse(r.read().decode().splitlines())
        if not rules.can_fetch(bot, URL):raise RuntimeError('ECA robots policy disallows results collection')
    except urllib.error.HTTPError as e:
        if e.code!=404:raise
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(user_agent='STCResults/1.0 (+https://www.stccricket.com.au/)')
        games=collect(page)
        browser.close()
    Path('public').mkdir(exist_ok=True)
    Path('public/results.json').write_text(json.dumps({'games':games,'asOf':datetime.now(timezone.utc).isoformat()},indent=2))
    print('Published data prepared for',len(games),'games')
