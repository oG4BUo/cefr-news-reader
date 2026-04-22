import feedparser, webbrowser
import re, os
import nltk, csv
from nltk.stem import WordNetLemmatizer

# --- 準備 ---
nltk.download('wordnet', quiet=True)
lemmatizer = WordNetLemmatizer()

def load_cefr_dict(file_path):
    new_dict = {}
    if os.path.exists(file_path):
        with open(file_path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                new_dict[row['word'].strip().lower()] = row['level'].strip().upper()
    else:
        print(f"警告: {file_path}が見つかりません。")
    return new_dict

# 辞書のロード（ファイル名は作成したものに合わせてください）
CEFR_DICT = load_cefr_dict("cefr_dict.csv")

def judge_cefr_level(text):
    is_japanese = bool(re.search(r'[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF]', text))
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    
    current_max_level = "A1"
    level_order = {"A1": 0, "A2": 1, "B1": 2, "B2": 3, "C1": 4, "C2": 5}
    
    if words:
        for word in words:
            lemma = lemmatizer.lemmatize(word, pos='v')
            level = CEFR_DICT.get(lemma)            
            if level and level in level_order and level_order[level] > level_order[current_max_level]:
                current_max_level = level

    if is_japanese:
        return f"JP ({current_max_level})", "#6c757d", "JP"
    
    colors = {"A1": "#28a745", "A2": "#92d050", "B1": "#ffc107", "B2": "#fd7e14", "C1": "#dc3545", "C2": "#6f42c1"}
    return current_max_level, colors.get(current_max_level, "#28a745"), "EN"

def create_news_html():
    RSS_URLS = ["https://rss.itmedia.co.jp/rss/2.0/news_bursts.xml", "https://hnrss.org/frontpage"]
    KEYWORDS = ["ai", "claude", "python", "adobe", "sony", "google", "dji"]
    seen_links = set()
    
    # ニュースデータを一時的に保存するリスト
    news_items = []

    # 1. ニュースの収集と判定
    for url in RSS_URLS:
        feed = feedparser.parse(url)
        # 変数名を is_english_site に合わせる（if ではなく is）
        is_english_site = "hnrss" in url or "bbc" in url or "verge" in url

        for entry in feed.entries:
            if entry.link in seen_links: continue
            
            # ★ここを書き換え：英語サイトなら無条件パス、日本語サイトならキーワードチェック
            if is_english_site or any(kw in entry.title.lower() for kw in KEYWORDS):
                label, color, lang = judge_cefr_level(entry.title)
                news_items.append({
                    "title": entry.title,
                    "link": entry.link,
                    "source": feed.feed.title,
                    "label": label,
                    "color": color,
                    "lang": lang
                })
                seen_links.add(entry.link)

    # 2. HTMLの組み立て
    html_content = f"""
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Tech News Reader (CEFR)</title>
        <style>
            body {{ font-family: -apple-system, sans-serif; background: #f0f2f5; padding: 20px; }}
            .container {{ max-width: 800px; margin: auto; }}
            .tab-container {{ margin-bottom: 20px; text-align: center; }}
            .tab-btn {{ 
                padding: 12px 24px; cursor: pointer; border: none; background: #ddd; 
                margin: 0 5px; border-radius: 5px; font-weight: bold; transition: 0.3s;
            }}
            .tab-btn.active {{ background: #007bff; color: white; }}
            .card {{ 
                background: white; padding: 15px; margin-bottom: 12px; border-radius: 8px; 
                box-shadow: 0 2px 5px rgba(0,0,0,0.1); display: flex; align-items: center; 
            }}
            .badge {{ 
                padding: 5px 10px; border-radius: 5px; color: white; font-weight: bold; 
                font-size: 0.8em; margin-right: 15px; min-width: 60px; text-align: center; 
            }}
            .title {{ text-decoration: none; color: #007bff; font-weight: bold; }}
            .source {{ font-size: 0.75em; color: #777; margin-top: 4px; }}
            .hidden {{ display: none; }}
        </style>
        <script>
            function filterNews(lang) {{
                // 全てのカードを一度隠す
                document.querySelectorAll('.card').forEach(card => card.classList.add('hidden'));
                // 指定された言語のカードだけ表示する
                document.querySelectorAll('.' + lang).forEach(card => card.classList.remove('hidden'));
                
                // ボタンの見た目を切り替える
                document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
                event.currentTarget.classList.add('active');
            }}
        </script>
    </head>
    <body>
        <div class="container">
            <h1>Daily Tech Insights</h1>
            
            <div class="tab-container">
                <button class="tab-btn active" onclick="filterNews('EN')">English News</button>
                <button class="tab-btn" onclick="filterNews('JP')">日本語ニュース</button>
            </div>

            <div id="news-list">
    """

    # ニュースカードをHTMLに追加
    for item in news_items:
        # 英語ニュースを初期表示にするため、JPには最初からhiddenクラスをつけておく
        hidden_class = "hidden" if item['lang'] == "JP" else ""
        
        html_content += f"""
                <div class="card {item['lang']} {hidden_class}">
                    <div class="badge" style="background-color: {item['color']};">{item['label']}</div>
                    <div>
                        <a class="title" href="{item['link']}" target="_blank">{item['title']}</a>
                        <div class="source">{item['source']}</div>
                    </div>
                </div>
        """

    html_content += """
            </div>
        </div>
    </body>
    </html>
    """

    # ファイル保存と表示
    file_path = "news.html"
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    full_path = "file://" + os.path.abspath(file_path) 
    webbrowser.open(full_path)
    print(f"Done! {file_path}を表示しました。")

if __name__ == "__main__":
    create_news_html()