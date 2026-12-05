"""
[infrastructure] 投稿リポジトリ

概要:
  PostエンティティのMongoDB永続化を担当する。
  投稿の保存・全件取得・ページネーション取得・日付範囲検索・
  ID検索・更新・削除の各CRUD操作を提供する。
"""

import re
from datetime import datetime

from bson import ObjectId
from flask import current_app

from app.domain.model.post import Post


class PostRepository:
    def __init__(self):
        self.post = current_app.mongo.posts

    def _to_entity(self, data):
        """
        MongoDBのドキュメントをPostエンティティへ変換する。
        raw_content / og_previews は新形式で追加されたフィールドのため、
        それらを持たない既存投稿は空で補い、従来どおり content(旧HTML)を表示できるようにする。
        """
        return Post(
            content=data["content"],
            timestamp=data["timestamp"],
            id=str(data["_id"]) if data.get("_id") is not None else None,
            raw_content=data.get("raw_content", ""),
            og_previews=data.get("og_previews", []),
        )

    def save(self, raw_content, content, og_previews):
        timestamp = datetime.now()
        post_data = {
            "raw_content": raw_content,
            "content": content,
            "og_previews": og_previews,
            "timestamp": timestamp,
        }
        return self.post.insert_one(post_data)

    def find_all(self):
        post_data = self.post.find().sort("timestamp", -1)
        return [self._to_entity(data) for data in post_data]

    def find_by_page(self, page_number, posts_per_page):
        post_data = (
            self.post.find().sort("timestamp", -1).skip(posts_per_page * (page_number - 1)).limit(posts_per_page)
        )
        return [self._to_entity(data) for data in post_data]

    def get_total_post_count(self):
        count = self.post.count_documents({})
        return count

    def find_by_date_range(self, start, end):
        post_data = self.post.find({"timestamp": {"$gte": start, "$lte": end}}).sort("timestamp", 1)
        return [self._to_entity(data) for data in post_data]

    def find_by_id(self, id):
        data = self.post.find_one({"_id": ObjectId(id)})
        if data:
            return self._to_entity(data)
        return None

    def update_by_id(self, id, raw_content, content, og_previews):
        result = self.post.update_one(
            {"_id": ObjectId(id)},
            {"$set": {"raw_content": raw_content, "content": content, "og_previews": og_previews}},
        )
        return result.modified_count > 0

    def delete_by_id(self, id):
        """
        指定されたIDのポストを削除します。
        :param id: 削除したいポストのID
        :return: 削除操作の結果
        """
        result = self.post.delete_one({"_id": ObjectId(id)})
        return result

    def search_by_keyword(self, keyword):
        escaped = re.escape(keyword)
        # 新形式は原文(raw_content)に、HTMLタグを含まない利用者の入力がそのまま入るため優先的に検索し、
        # 原文を持たない既存投稿のために表示用HTML(content)も対象に含める。
        query = {
            "$or": [
                {"raw_content": {"$regex": escaped, "$options": "i"}},
                {"content": {"$regex": escaped, "$options": "i"}},
            ]
        }
        post_data = self.post.find(query).sort("timestamp", -1)
        return [self._to_entity(data) for data in post_data]
