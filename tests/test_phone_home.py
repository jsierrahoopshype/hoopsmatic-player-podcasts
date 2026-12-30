"""The front page on phones: short ranking rows, 8 videos and a button that
says how many there are, nothing dropped from the HTML."""
import re

from pp import config, feed
from tests.test_feed import ctx_for, it

JS = (config.SITE_SRC / "app.js").read_text(encoding="utf-8")
CSS = (config.SITE_SRC / "style.css").read_text(encoding="utf-8")
PHONE = CSS[CSS.index("/* ==== phones: the rankings in short rows"):]


def test_the_page_says_how_many_videos_there_are():
    items = [it(i, i * 0.1, 1000 - i) for i in range(30)]
    html = feed.feed_html(feed.home(ctx_for(items)), ctx_for(items))
    assert 'data-first="12" data-total="30"' in html
    assert html.count('<article class="vc ') == 12      # all 12 stay in the HTML; the script folds 4 on phones


def test_script_folds_only_on_the_front_page_on_phones():
    assert "brief = !!document.getElementById('rankings') && window.matchMedia('(max-width:768px)').matches" in JS
    assert "brief ? 8 : BATCH" in JS and "brief || autos >= AUTO" in JS
    assert "'Show ' + Math.min(BATCH, all - now) + ' more of '" in JS


def test_phone_styles_text_14px_fields_16px_and_nothing_hidden():
    sizes = [float(n) for n in re.findall(r"font-size:([\d.]+)px", PHONE)]
    assert ".vc[hidden]{display:none}" in CSS      # .vc is a flex box: hidden alone would not hide it
    assert sizes and min(sizes) >= 14
    assert not re.search(r"font-size:[\d.]*r?em", PHONE)
    assert "display:none" not in PHONE
    assert re.search(r"\.sel\{[^}]*font-size:16px", CSS)


def test_players_page_on_phones_50_at_a_time_with_a_search_over_all():
    block = JS[JS.index("/* The Players page on phones"):JS.index('/* "Most talked about" module')]
    assert "var STEP = 50" in block and "(max-width:768px)" in block
    assert "' more of ' + n" in block                       # the button says how many there are
    assert "innerHTML" not in block and ".remove()" not in block   # rows are hidden, never dropped
    assert "history.replaceState" in block                  # Back finds the list as it was
    rules = CSS[CSS.index("/* ==== phones: the Players and Teams lists"):]
    sizes = [int(n) for n in re.findall(r"font-size:(\d+)px", rules)]
    assert sizes and min(sizes) >= 14
