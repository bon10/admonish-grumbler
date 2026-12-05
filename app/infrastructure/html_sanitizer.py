"""
[infrastructure] HTMLサニタイザ

概要:
  投稿本文のレンダリング結果(Markdown変換後のHTML)から、安全なタグ・属性だけを
  残して危険な要素を除去する。利用者が原文に生HTMLや <script>、イベントハンドラ属性
  (onclick 等)を書き込んでも実行されないようにするための防御。

  Python-Markdown は既定でHTMLをサニタイズせず生HTMLを素通しするため、
  レンダリングの最後にこのサニタイズを必ず通す。

  外部ライブラリ(bleach/nh3)を増やさず、既に依存している BeautifulSoup(bs4) で
  許可リスト(allowlist)方式で実装する。許可リストに無いタグは中身(テキスト)を残して
  タグだけ外し、<script>/<style> は中身ごと破棄する。
"""

from bs4 import BeautifulSoup, Comment

# 本文として許可するタグ。Markdown(nl2br/fenced_code/attr_list)が生成しうる範囲に限定する
ALLOWED_TAGS = {
    "p", "br", "hr", "span", "div",
    "h1", "h2", "h3", "h4", "h5", "h6",
    "strong", "b", "em", "i", "u", "s", "del", "mark", "sub", "sup",
    "code", "pre", "kbd", "samp",
    "blockquote", "ul", "ol", "li", "dl", "dt", "dd",
    "a", "img",
    "table", "thead", "tbody", "tr", "th", "td",
}

# タグごとに許可する属性
ALLOWED_ATTRS = {
    "a": {"href", "title", "target", "rel"},
    "img": {"src", "alt", "title"},
    # fenced_code のシンタックスハイライトは class を使うため全タグで class を許可する
    "*": {"class"},
}

# 中身ごと丸ごと破棄するタグ
DROP_WHOLE = {"script", "style", "iframe", "object", "embed", "form", "input", "button"}

# href/src で許可するURLスキーム
ALLOWED_SCHEMES = ("http://", "https://", "mailto:", "/")


def _is_safe_url(value):
    if value is None:
        return False
    v = value.strip()
    # 相対URL(スキームなし、かつ "javascript:" 等でない)は許可
    if v.startswith(ALLOWED_SCHEMES):
        return True
    # スキーム区切り ":" を含まなければ相対パス/フラグメントとみなして許可
    if ":" not in v.split("/")[0]:
        return True
    return False


def sanitize_html(html):
    if not html:
        return ""

    soup = BeautifulSoup(html, "html.parser")

    # HTMLコメント(<!-- -->)を除去
    for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
        comment.extract()

    for tag in soup.find_all(True):
        name = tag.name.lower()

        # 中身ごと破棄
        if name in DROP_WHOLE:
            tag.decompose()
            continue

        # 許可リスト外のタグは中身(テキスト・子要素)を残してタグだけ剥がす
        if name not in ALLOWED_TAGS:
            tag.unwrap()
            continue

        # 属性を許可リストで絞り込む
        allowed = ALLOWED_ATTRS.get(name, set()) | ALLOWED_ATTRS["*"]
        for attr in list(tag.attrs):
            if attr.lower() not in allowed:
                # on* などのイベントハンドラ属性や style はここで落ちる
                del tag.attrs[attr]
                continue
            # href/src は危険スキーム(javascript: など)を除去
            if attr.lower() in ("href", "src") and not _is_safe_url(tag.attrs[attr]):
                del tag.attrs[attr]

        # 外部リンクは target/rel を安全側に固定する
        if name == "a" and tag.get("href"):
            tag["target"] = "_blank"
            tag["rel"] = "noopener noreferrer"

    return str(soup)
