import json

from pp import sitemap

U = "https://hoopsmatic.com/player-podcasts/"


def page(views, stamp):
    return "<h1>Rankings</h1><!--volatile--><span>Updated %s</span><!--/volatile--><td>%s</td>" % (stamp, views)


def test_lastmod_stays_when_only_the_stamp_changes():
    s1 = sitemap.update_state({}, {U: page("1.2M", "Oct 25")}, "2026-10-25")
    s2 = sitemap.update_state(s1, {U: page("1.2M", "Oct 26")}, "2026-10-26")
    assert s2[U]["lastmod"] == "2026-10-25"


def card(vid, views, title="Episode"):
    return ('<div class="vc"><a class="vc-media" href="https://www.youtube.com/watch?v=%s"></a>'
            '<div class="vc-meta">%s views</div>%s</div>' % (vid, views, title))


def test_views_ranks_order_and_retitled_videos_move_no_date():
    a = page("1.2M", "Oct 25") + "<p>No. 4</p>" + card("aaaaaaaaaaa", "9.9K") + card("bbbbbbbbbbb", "8K")
    b = page("1.3M", "Oct 26") + "<p>No. 5</p>" + card("bbbbbbbbbbb", "11K", "New title") + card("aaaaaaaaaaa", "10K")
    s1 = sitemap.update_state({}, {U: a}, "2026-10-25")
    s2 = sitemap.update_state(s1, {U: b}, "2026-10-26")
    assert s2 == s1


def test_a_new_video_or_new_words_move_the_date():
    a = page("1.2M", "Oct 25") + card("aaaaaaaaaaa", "9.9K")
    s1 = sitemap.update_state({}, {U: a}, "2026-10-25")
    for b in (a + card("ccccccccccc", "1K"), a + "<p>New host</p>", a + '<a href="/player-podcasts/x/">1</a>',
              '<meta name="description" content="Other">' + a):
        assert sitemap.update_state(s1, {U: b}, "2026-10-26")[U]["lastmod"] == "2026-10-26"


def test_a_new_video_in_the_list_the_page_loads_moves_the_date():
    html = '<section data-src="/player-podcasts/data/feed-player-x.json?v=%s"></section>'
    feeds = lambda *rows: {"data/feed-player-x.json": json.dumps({"now": "t", "rows": rows})}  # noqa: E731
    s1 = sitemap.update_state({}, {U: html % "1"}, "2026-10-25", feeds(["aaaaaaaaaaa", 5]))
    same = sitemap.update_state(s1, {U: html % "2"}, "2026-10-26", feeds(["aaaaaaaaaaa", 6]))
    assert same == s1
    more = sitemap.update_state(s1, {U: html % "3"}, "2026-10-26", feeds(["aaaaaaaaaaa", 6], ["bbbbbbbbbbb", 1]))
    assert more[U]["lastmod"] == "2026-10-26"


def test_a_hash_of_an_older_rule_keeps_its_date():
    s = sitemap.update_state({U: {"hash": "old", "lastmod": "2026-10-20"}}, {U: "a"}, "2026-10-26")
    assert s[U]["lastmod"] == "2026-10-20"
    assert sitemap.update_state(s, {U: "b"}, "2026-10-27")[U]["lastmod"] == "2026-10-27"


def test_new_and_removed_urls():
    s1 = sitemap.update_state({}, {U: "a"}, "2026-10-25")
    s2 = sitemap.update_state(s1, {U: "a", U + "club-520/": "b"}, "2026-10-26")
    assert s2[U]["lastmod"] == "2026-10-25"
    assert s2[U + "club-520/"]["lastmod"] == "2026-10-26"
    s3 = sitemap.update_state(s2, {U: "a"}, "2026-10-27")
    assert list(s3) == [U]


def test_rendered_sitemap_uses_hoopsmatic_urls():
    xml = sitemap.render(sitemap.update_state({}, {U: "a"}, "2026-10-25"))
    assert "<loc>https://hoopsmatic.com/player-podcasts/</loc><lastmod>2026-10-25</lastmod>" in xml
    assert "github.io" not in xml


def test_a_new_style_version_moves_no_date():
    a = '<link href="/player-podcasts/assets/style.css?v=%s"><script src="/player-podcasts/assets/app.js?v=%s"></script>'
    s1 = sitemap.update_state({}, {U: a % ("72ce0b72bd", "72ce0b72bd")}, "2026-10-25")
    s2 = sitemap.update_state(s1, {U: a % ("0123456789", "0123456789")}, "2026-10-26")
    assert s2 == s1
