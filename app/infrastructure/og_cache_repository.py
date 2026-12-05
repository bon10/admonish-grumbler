"""
[infrastructure] OGPキャッシュリポジトリ

概要:
  URLごとのOGP(Open Graph Protocol)取得結果をMongoDBにキャッシュする。
  OGP取得は外部サイトへのHTTPアクセスを伴い数秒かかるため、同じURLを何度も
  取得しないよう結果を保存し、一定期間内は再取得せずキャッシュを返す。

  本文HTMLにOGPを焼き込まず、投稿の保存・更新時にここから構造化データを引く用途で使う。
  取得は書き込み(投稿作成/更新)の経路でのみ行い、表示(読み取り)では行わない。
"""

from datetime import datetime, timedelta

from flask import current_app

from app.infrastructure.opengraph_client import OpenGraphClient

# 取得成功したOGPを再利用する期間
SUCCESS_TTL = timedelta(days=30)
# OGPが無い/取得失敗したURLを再取得するまでの期間(一時的な失敗からの復帰用に短め)
FAILURE_TTL = timedelta(days=1)


class OgCacheRepository:
    def __init__(self):
        self.collection = current_app.mongo.og_cache

    def get_or_fetch(self, url):
        """
        URLのOGPデータ(title/description/image)を返す。キャッシュが有効ならそれを返し、
        無い/期限切れなら取得してキャッシュを更新する。OGPが無ければNoneを返す。
        """
        now = datetime.now()
        cached = self.collection.find_one({"_id": url})
        if cached:
            ttl = SUCCESS_TTL if cached.get("data") else FAILURE_TTL
            if now - cached["fetched_at"] < ttl:
                return cached.get("data")

        data = OpenGraphClient.get_opengraph_data(url)
        # 画像URLが http(s) でないOGPは、表示時の混在コンテンツ/危険スキームを避けるため採用しない
        if data and not str(data.get("image", "")).startswith(("http://", "https://")):
            data = None

        self.collection.update_one(
            {"_id": url},
            {"$set": {"data": data, "fetched_at": now}},
            upsert=True,
        )
        return data
