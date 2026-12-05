"""
[infrastructure] メッセージ変換ユーティリティ

概要:
  投稿の原文(Markdown)を表示用HTMLに変換する処理を提供する。
  変換は「Markdown→HTML」「テキスト中のURLを<a>タグ化」「サニタイズ」の順で行う。
  外部ライブラリ(markdown)に依存するため、infrastructure層に配置している。

  OGP(リンクのリッチプレビュー)はここでは本文に焼き込まない。本文HTMLとOGPを
  分離して持つため、OGP対象のURL抽出(extract_urls)だけを提供し、取得・描画は
  呼び出し側(usecase/テンプレート)に委ねる。
"""
import re

from markdown import markdown

from app.infrastructure.html_sanitizer import sanitize_html

# 本文中のURLを検出する正規表現。リンク化とOGP対象URL抽出で共用する
URL_PATTERN = r'https?://[^\s<>"\'()]+'


class MessageConverter:
    @staticmethod
    def convert_message(text):
        # Markdown変換後のリンクが二重に変換されないように、既に <a> タグで囲まれていないURLのみを変換
        # href属性の値でないURLにマッチする
        url_pattern = r'(?<!href=")' + URL_PATTERN
        html_link_pattern = r'<a href="\g<0>" target="_blank">\g<0></a>'
        converted_text = re.sub(url_pattern, html_link_pattern, text)
        return converted_text

    @staticmethod
    def convert_markdown(text):
        extensions = [
            "attr_list",  # HTMLにクラスなどを付与できる
            "fenced_code",  # コードのシンタックスハイライト用
            "nl2br",  # 改行を有効にする
        ]
        converted_text = markdown(text, extensions=extensions)
        return converted_text

    @staticmethod
    def render_content(raw_content):
        """
        原文(Markdown)を表示用の本文HTMLに変換する。
        Markdown変換 → URLのリンク化 → サニタイズ の順に通す。
        Python-Markdownは生HTMLを素通しするため、最後に必ずサニタイズする。
        """
        html = MessageConverter.convert_markdown(raw_content)
        html = MessageConverter.convert_message(html)
        html = sanitize_html(html)
        return html

    @staticmethod
    def extract_urls(text):
        """原文からOGP取得対象のURL一覧を、出現順・重複排除で返す。"""
        urls = re.findall(URL_PATTERN, text or "")
        seen = set()
        unique_urls = []
        for url in urls:
            if url not in seen:
                seen.add(url)
                unique_urls.append(url)
        return unique_urls
