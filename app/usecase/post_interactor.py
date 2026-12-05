"""
[usecase] 投稿ユースケース

概要:
  投稿(Post)に関するアプリケーションロジックを制御する。
  投稿の作成(Markdown変換・リンク化・OGPプレビュー付与)、
  一覧取得(ページネーション・JST変換)、更新、削除を担当する。
  infrastructure層のRepository・Converter・OpenGraphClientを組み合わせて処理を実行する。
"""
import logging

import pytz

from app.infrastructure.message_converter import MessageConverter
from app.infrastructure.og_cache_repository import OgCacheRepository
from app.infrastructure.post_repository import PostRepository

# UTCのタイムゾーンオブジェクト
utc_timezone = pytz.timezone("UTC")

# JSTのタイムゾーンオブジェクト
jst_timezone = pytz.timezone("Asia/Tokyo")


def _build_post_fields(content):
    """
    投稿の原文(content)から、保存に必要な3つの値を組み立てて返す。
    - raw_content : 利用者が入力した原文(編集時に戻す正データ)
    - body_html   : 表示用の本文HTML(Markdown変換・リンク化・サニタイズ済み。OGPは含めない)
    - og_previews : 本文中のURLから取得したOGPの構造化データ一覧(本文HTMLとは別に持つ)
    """
    body_html = MessageConverter.render_content(content)

    og_cache = OgCacheRepository()
    og_previews = []
    for url in MessageConverter.extract_urls(content):
        data = og_cache.get_or_fetch(url)
        if data:
            og_previews.append({**data, "url": url})

    return content, body_html, og_previews


class PostInteractor:
    def create_post(self, content):
        post_repository = PostRepository()
        raw_content, body_html, og_previews = _build_post_fields(content)
        post = post_repository.save(raw_content, body_html, og_previews)
        logging.info(f"New post created: {post}")
        return post

    def get_all_posts(self):
        post_repository = PostRepository()
        return post_repository.find_all()

    def get_posts_by_page(self, page_number, posts_per_page):
        post_repository = PostRepository()

        posts = post_repository.find_by_page(page_number, posts_per_page)
        for post in posts:
            # 本文HTML(content)・原文(raw_content)・OGP(og_previews)はリポジトリ取得時点で
            # 既に揃っているため、ここでは表示用に時刻をJSTへ変換するだけ。
            utc_time = post.timestamp
            jst_time = utc_time.replace(tzinfo=utc_timezone).astimezone(jst_timezone)
            post.timestamp = jst_time
        return posts

    def get_total_post_count(self):
        post_repository = PostRepository()
        return post_repository.get_total_post_count()

    def update_post(self, post_id, content):
        post_repository = PostRepository()
        raw_content, body_html, og_previews = _build_post_fields(content)
        return post_repository.update_by_id(post_id, raw_content, body_html, og_previews)

    def delete_post(self, post_id):
        post_repository = PostRepository()
        return post_repository.delete_by_id(post_id)
