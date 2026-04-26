import time
import schedule
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
import threading

TELEGRAM_BOT_TOKEN = "8553645734:AAGJujsPWdTj-tkqDWzRfTM018itC-zBduA"
TELEGRAM_CHAT_ID = "1667353086"
RUN_HOUR = 9
RUN_MINUTE = 0

RSS_FEEDS = [
    {"name": "Social Media Examiner", "url": "https://www.socialmediaexaminer.com/feed/", "emoji": "📰"},
    {"name": "Hootsuite Blog",         "url": "https://blog.hootsuite.com/feed/",          "emoji": "🦉"},
    {"name": "Buffer Blog",            "url": "https://buffer.com/resources/feed/",         "emoji": "📊"},
    {"name": "Search Engine Journal",  "url": "https://www.searchenginejournal.com/feed/",  "emoji": "🔍"},
    {"name": "Neil Patel Blog",        "url": "https://neilpatel.com/blog/feed/",            "emoji": "📈"},
    {"name": "HubSpot Marketing",      "url": "https://blog.hubspot.com/marketing/rss.xml",  "emoji": "🧡"},
]

KEYWORDS = ["instagram","meta","facebook","algorithm","reels","reach","ads","advertising","engagement","organic"]

# ─── قاموس التوصيات حسب الموضوع ──────────────────────────
def get_arabic_context(title):
    t = title.lower()

    # ترجمة بسيطة للعنوان بناءً على كلمات مفتاحية
    topic = "تحديث عام"
    summary = "تحديث جديد في عالم السوشيال ميديا يستحق الانتباه."
    recommendation = "تابع التفاصيل وطبّق ما يناسب استراتيجيتك."
    avoid = "لا تتجاهل التغييرات — التكيف المبكر أفضل من الانتظار."

    if "algorithm" in t or "ranking" in t:
        topic = "تحديث الخوارزمية"
        summary = "تغيير في طريقة ترتيب المحتوى وتوزيعه على المنصة."
        recommendation = "راجع أداء المحتوى الحالي وكيّف استراتيجيتك مع التغيير الجديد."
        avoid = "لا تستمر بنفس أسلوب النشر القديم بعد تغيير الخوارزمية."

    elif "reels" in t:
        topic = "تحديث الريلز"
        summary = "معلومات جديدة عن آلية عمل الريلز والانتشار فيها."
        recommendation = "ركّز على أول 3 ثواني من الريلز واجعل المحتوى قابل للمشاركة."
        avoid = "تجنب الريبوست من تيك توك — استخدم محتوى أصلي."

    elif "reach" in t or "organic" in t:
        topic = "الانتشار العضوي"
        summary = "تحديث يخص مدى وصول المحتوى العضوي للجمهور."
        recommendation = "ارفع معدل التفاعل بالرد على التعليقات ونشر محتوى يشجع على المشاركة."
        avoid = "لا تعتمد فقط على الإعلانات — الانتشار العضوي مهم للمصداقية."

    elif "ads" in t or "advertising" in t or "meta ads" in t:
        topic = "تحديث Meta Ads"
        summary = "تغيير في منظومة الإعلانات على ميتا يؤثر على الأداء والتكلفة."
        recommendation = "نوّع الكريتف وجرب فورمات جديدة للإعلانات مع التحديث."
        avoid = "لا تبقى على نفس الإعلانات القديمة — الخوارزمية تعاقب التكرار."

    elif "engagement" in t:
        topic = "التفاعل والإنقيجمنت"
        summary = "معلومات حول كيفية زيادة التفاعل على المنصة."
        recommendation = "ارفع معدل التفاعل بطرح أسئلة وعمل بولز في السطوري."
        avoid = "تجنب طلب اللايك والتعليق بشكل مباشر — ميتا تعاقب على ذلك."

    elif "instagram" in t:
        topic = "تحديث انستقرام"
        summary = "جديد من انستقرام يؤثر على طريقة عمل المنصة."
        recommendation = "جرب الميزات الجديدة أول ما تنزل — انستقرام تكافئ المبكرين."
        avoid = "لا تتجاهل التحديثات الجديدة — التكيف المبكر يعطيك ميزة تنافسية."

    elif "facebook" in t or "meta" in t:
        topic = "تحديث فيسبوك / ميتا"
        summary = "تغيير جديد من ميتا يشمل فيسبوك أو منصاتها."
        recommendation = "راجع إعدادات حملاتك الإعلانية وتأكد من توافقها مع التحديث."
        avoid = "لا تفترض أن ما نجح قبل سينجح بعد التحديث — اختبر دائماً."

    elif "content" in t or "strategy" in t:
        topic = "استراتيجية المحتوى"
        summary = "نصائح وتوجهات جديدة في عالم استراتيجية المحتوى."
        recommendation = "طبّق مبدأ التنويع في المحتوى — صور، فيديو، كاروسيل، ستوري."
        avoid = "لا تنشر نفس نوع المحتوى كل يوم — التنوع يرفع الانتشار."

    return topic, summary, recommendation, avoid


def fetch_rss(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=15)
        r.raise_for_status()
        root = ET.fromstring(r.content)
        return [
            {
                "title": item.findtext("title", "").strip(),
                "link":  item.findtext("link",  "").strip(),
                "date":  item.findtext("pubDate","").strip(),
            }
            for item in root.findall(".//item")
        ]
    except Exception as e:
        print(f"  خطأ: {e}")
        return []


def is_relevant(title):
    return any(k in title.lower() for k in KEYWORDS)


def is_recent(pub_date_str, days=7):
    if not pub_date_str:
        return True
    try:
        from email.utils import parsedate_to_datetime
        d = parsedate_to_datetime(pub_date_str)
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d > datetime.now(timezone.utc) - timedelta(days=days)
    except:
        return True


def send_telegram(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    for chunk in [text[i:i+4000] for i in range(0, len(text), 4000)]:
        try:
            requests.post(url, json={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": chunk,
                "parse_mode": "Markdown",
                "disable_web_page_preview": True
            }, timeout=15)
        except Exception as e:
            print(f"خطأ تيلقرام: {e}")
        time.sleep(0.4)


def run_daily_report():
    print(f"\n🚀 تقرير - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    articles = []

    for feed in RSS_FEEDS:
        print(f"🔍 {feed['name']}...")
        for art in fetch_rss(feed["url"]):
            if is_relevant(art["title"]) and is_recent(art["date"]):
                articles.append({**art, "source": feed["name"], "emoji": feed["emoji"]})

    today = datetime.now().strftime("%Y/%m/%d")

    if not articles:
        send_telegram(
            f"📊 *تقرير Meta & Instagram*\n"
            f"📅 {today}\n\n"
            f"✅ ما في أخبار جديدة اليوم، كل شي ثابت."
        )
        return

    # Header
    send_telegram(
        f"📊 *تقرير Meta & Instagram اليومي*\n"
        f"📅 {today}\n"
        f"🔢 {len(articles)} خبر جديد\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━"
    )
    time.sleep(1)

    for i, art in enumerate(articles[:12], 1):
        topic, summary, recommendation, avoid = get_arabic_context(art["title"])

        msg = (
            f"{art['emoji']} *{art['source']}*\n"
            f"🏷 الموضوع: {topic}\n\n"
            f"📌 *العنوان:*\n{art['title']}\n\n"
            f"📝 *الملخص:*\n{summary}\n\n"
            f"✅ *كيف تستفيد:*\n{recommendation}\n\n"
            f"⚠️ *تجنب:*\n{avoid}\n\n"
            f"🔗 [اقرأ المقال كاملاً]({art['link']})\n\n"
            f"───────────────────"
        )
        send_telegram(msg)
        time.sleep(0.5)

    send_telegram(
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"✅ *انتهى التقرير اليومي*\n"
        f"⏰ التالي غداً الساعة {RUN_HOUR:02d}:{RUN_MINUTE:02d}\n\n"
        f"_أرسل /update للتحديث الفوري_"
    )
    print(f"✅ تم إرسال {len(articles)} خبر")


def listen():
    last = None
    while True:
        try:
            p = {"timeout": 20}
            if last:
                p["offset"] = last
            r = requests.get(
                f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates",
                params=p, timeout=25
            )
            for u in r.json().get("result", []):
                last = u["update_id"] + 1
                txt = u.get("message", {}).get("text", "")
                cid = str(u.get("message", {}).get("chat", {}).get("id", ""))
                if cid != TELEGRAM_CHAT_ID:
                    continue
                if txt == "/update":
                    send_telegram("🔄 جاري تشغيل تقرير فوري...")
                    run_daily_report()
                elif txt == "/status":
                    send_telegram(
                        f"✅ *البوت شغال*\n"
                        f"⏰ التقرير القادم: {RUN_HOUR:02d}:{RUN_MINUTE:02d}\n"
                        f"📋 {len(RSS_FEEDS)} مصدر RSS"
                    )
                elif txt == "/help":
                    send_telegram(
                        "*الأوامر المتاحة:*\n\n"
                        "/update — تقرير فوري الحين\n"
                        "/status — حالة البوت\n"
                        "/help — قائمة الأوامر"
                    )
        except:
            pass
        time.sleep(2)


def main():
    print("🤖 Meta News Bot (عربي) — بدء التشغيل")
    send_telegram(
        f"🟢 *Meta News Bot شغال!*\n\n"
        f"⏰ تقرير يومي الساعة {RUN_HOUR:02d}:{RUN_MINUTE:02d}\n"
        f"📋 {len(RSS_FEEDS)} مصدر\n"
        f"🇸🇦 التقارير بالعربي مع ملخص وتوصيات\n\n"
        f"أرسل /update للتقرير الفوري"
    )
    schedule.every().day.at(f"{RUN_HOUR:02d}:{RUN_MINUTE:02d}").do(run_daily_report)
    threading.Thread(target=listen, daemon=True).start()
    print(f"✅ جاهز — التقرير يومياً {RUN_HOUR:02d}:{RUN_MINUTE:02d}")
    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()
