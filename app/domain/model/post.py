"""
[domain] 投稿エンティティ

概要:
  ユーザーが投稿する愚痴・つぶやきを表すドメインモデル。
  利用者が入力した原文(raw_content)を正とし、表示用HTML(content)は
  原文から生成した派生物として保持する。OGP(リンクのリッチプレビュー)は
  本文HTMLに焼き込まず、構造化データの一覧(og_previews)として別に持つ。
"""


class Post:
    def __init__(self, content, timestamp, id=None, raw_content="", og_previews=None):
        # 表示用の本文HTML(原文をMarkdown変換・リンク化・サニタイズしたもの)
        self.content = content
        # 利用者が入力した原文。編集時はこれをそのままテキストエリアへ戻す
        self.raw_content = raw_content
        # 本文中のURLから取得したOGPの構造化データ一覧(各要素: title/description/image/url)
        self.og_previews = og_previews if og_previews is not None else []
        self.timestamp = timestamp
        self.id = id
