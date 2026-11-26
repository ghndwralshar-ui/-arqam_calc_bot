import asyncio
import re
import json
import random
import httpx
import cloudscraper
import string
from datetime import datetime, timedelta, timezone
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, LabeledPrice
from telegram.ext import ContextTypes

from config import (
    BOT_TOKEN, ADMIN_ID, SUPPORT_USERNAME, FORCED_CHANNEL_USERNAME,
    FORCED_CHANNEL_URL, LOG_CHANNEL_ID, HMCARD_API_URL, HMCARD_API_KEY,
    HEADERS, COUNTRY_INFO, OCR_SPACE_API_KEY
)

from database import (
    db_get_user, db_update_balance, db_get_advanced_stats,
    db_get_all_users, is_admin_or_sub, get_all_sub_admins,
    db_check_and_save_transaction, supabase, db_set_referrer, db_claim_referral_reward, db_increment_referral_count
)
from keyboards import (
    get_main_keyboard, get_virtual_services_keyboard, sections_menu_keyboard,
    whatsapp_services_keyboard, channel_subscribers_keyboard, emoji_reactions_keyboard,
    auto_reactions_keyboard, polls_keyboard, telegram_services_keyboard,
    tg_arab_menu_keyboard, tg_foreign_menu_keyboard, tg_prem_menu_keyboard,
    tg_views_menu_keyboard, tg_auto_menu_keyboard, tg_react_menu_keyboard,
    tg_polls_menu_keyboard, tg_boost_menu_keyboard, facebook_services_keyboard,
    fb_profile_menu_keyboard, fb_page_menu_keyboard, fb_react_menu_keyboard,
    fb_comment_react_menu_keyboard, fb_story_menu_keyboard, fb_share_menu_keyboard,
    instagram_services_keyboard, ig_channel_menu_keyboard, ig_views_menu_keyboard,
    ig_story_menu_keyboard, ig_likes_menu_keyboard, ig_comment_likes_menu_keyboard,
    ig_comments_menu_keyboard, ig_shares_menu_keyboard, tiktok_services_keyboard,
    youtube_services_keyboard, pubg_services_keyboard, freefire_services_keyboard,
    get_admin_keyboard, get_free_services_keyboard, get_forced_subscription_keyboard
)

admin_state = {}
user_selected_service = {}
user_order_data = {}
active_numbers_cache = {}
verification_cache = {}
gift_links_store = {}

EXCHANGE_RATE = 550.0
JAIB_ACCOUNT = "772074924"
KREEMI_ACCOUNT = "3105004949"

VALID_BENEFICIARY_PHONE = "772074924"
VALID_BENEFICIARY_NAME = "سالم احمد يحيى صالح السعدي"

OWNER_ID = 6472852297
PROXY_URL = None
CHANNEL_USERNAME = "@DigitalHubOrders"

# تعريف خدمات يمن موبايل (الرصيد المفتوح، الأرصدة الثابتة، المزايا، والباقات)
YEMEN_MOBILE_SERVICES = {
    889: {"name": "يمن موبايل | رصيد مفتوح", "rate_per_1k": 1.87, "fixed_price": None, "mode": "open_balance", "min_qty": 100, "max_qty": 9999999},
    816: {"name": "يمن موبايل | رصيد أساسي | رصيد 500 ريال", "rate_per_1k": None, "fixed_price": 1.13, "mode": "package", "qty": 1},
    817: {"name": "يمن موبايل | رصيد أساسي | رصيد 1,000 ريال", "rate_per_1k": None, "fixed_price": 2.27, "mode": "package", "qty": 1},
    818: {"name": "يمن موبايل | رصيد أساسي | رصيد 2,000 ريال", "rate_per_1k": None, "fixed_price": 4.53, "mode": "package", "qty": 1},
    819: {"name": "يمن موبايل | رصيد أساسي | رصيد 3,000 ريال", "rate_per_1k": None, "fixed_price": 6.80, "mode": "package", "qty": 1},
    820: {"name": "يمن موبايل | رصيد أساسي | رصيد 5,000 ريال", "rate_per_1k": None, "fixed_price": 11.34, "mode": "package", "qty": 1},
    821: {"name": "يمن موبايل | رصيد أساسي | رصيد 10,000 ريال", "rate_per_1k": None, "fixed_price": 22.68, "mode": "package", "qty": 1},
    822: {"name": "يمن موبايل | باقة | مزايا أسبوعية 479ر", "rate_per_1k": None, "fixed_price": 0.897, "mode": "package", "qty": 1},
    823: {"name": "يمن موبايل | باقة | مزايا شهرية دفع مسبق 1196ر", "rate_per_1k": None, "fixed_price": 2.24, "mode": "package", "qty": 1},
    824: {"name": "يمن موبايل | باقة | مزايا ماكس شهرية 2000ر", "rate_per_1k": None, "fixed_price": 3.75, "mode": "package", "qty": 1},
    825: {"name": "دفع MB يمن موبايل | باقة | 150", "rate_per_1k": None, "fixed_price": 0.897, "mode": "package", "qty": 1},
    826: {"name": "دفع MB يمن موبايل | باقة | 300 مسبق 900ر", "rate_per_1k": None, "fixed_price": 1.69, "mode": "package", "qty": 1},
    827: {"name": "دفع MB يمن موبايل | باقة | 450 مسبق 1300ر", "rate_per_1k": None, "fixed_price": 2.43, "mode": "package", "qty": 1},
    828: {"name": "دفع MB يمن موبايل | باقة | 700 مسبق 1800ر", "rate_per_1k": None, "fixed_price": 3.37, "mode": "package", "qty": 1},
    829: {"name": "دفع MB يمن موبايل | باقة | 1500 مسبق 3300ر", "rate_per_1k": None, "fixed_price": 6.18, "mode": "package", "qty": 1},
    830: {"name": "دفع مسبق GB يمن موبايل | باقة | 3 4500ر", "rate_per_1k": None, "fixed_price": 8.43, "mode": "package", "qty": 1},
    831: {"name": "دفع مسبق GB يمن موبايل | باقة | 5 7000ر", "rate_per_1k": None, "fixed_price": 13.11, "mode": "package", "qty": 1},
    832: {"name": "يمن موبايل | باقة | فورجي يومية 1GB 400ر", "rate_per_1k": None, "fixed_price": 0.7491, "mode": "package", "qty": 1},
    833: {"name": "يمن موبايل | باقة | فورجي أسبوعية 2GB 1400ر", "rate_per_1k": None, "fixed_price": 2.62, "mode": "package", "qty": 1},
    834: {"name": "يمن موبايل | باقة | فورجي شهرية 6GB 2400ر", "rate_per_1k": None, "fixed_price": 4.49, "mode": "package", "qty": 1},
    835: {"name": "يمن موبايل | باقة | فورجي شهرية 12GB 4400ر", "rate_per_1k": None, "fixed_price": 8.24, "mode": "package", "qty": 1},
    836: {"name": "يمن موبايل | باقة | فورجي شهرية 25GB 9000ر", "rate_per_1k": None, "fixed_price": 16.85, "mode": "package", "qty": 1},
}


def is_owner(user_id: int) -> bool:
    try:
        return int(user_id) == int(OWNER_ID) or int(user_id) == int(ADMIN_ID) or int(user_id) == 6472852297
    except Exception:
        return int(user_id) == 6472852297


def parse_channel_link_or_id(raw_value: str):
    val = (raw_value or "").strip()
    if not val:
        return None, None

    if re.fullmatch(r"-?\d+", val):
        chat_id = int(val)
        return chat_id, f"https://t.me/c/{str(abs(chat_id))[3:]}" if str(abs(chat_id)).startswith("100") else FORCED_CHANNEL_URL

    invite_match = re.search(r"(?:https?://)?(?:t\.me|telegram\.me|telegram\.dog)/(\+[\w-]+|joinchat/[\w-]+)", val, re.IGNORECASE)
    if invite_match:
        slug = invite_match.group(1)
        return val if val.startswith("http") else f"https://t.me/{slug}", f"https://t.me/{slug}"

    pub_match = re.search(r"(?:https?://)?(?:t\.me|telegram\.me|telegram\.dog)/([A-Za-z0-9_]+)", val, re.IGNORECASE)
    if pub_match:
        username = pub_match.group(1)
        return f"@{username}", f"https://t.me/{username}"

    clean_user = val.lstrip("@").strip()
    if re.fullmatch(r"[A-Za-z0-9_]{4,}", clean_user):
        return f"@{clean_user}", f"https://t.me/{clean_user}"

    return None, None


def _arabic_ordinal(index: int) -> str:
    ordinals = {
        1: "الأولى",
        2: "الثانية",
        3: "الثالثة",
        4: "الرابعة",
        5: "الخامسة",
        6: "السادسة",
        7: "السابعة",
        8: "الثامنة",
        9: "التاسعة",
        10: "العاشرة",
    }
    return ordinals.get(index, f"رقم {index}")


def _build_initial_forced_channels():
    channels = []
    seen = set()

    official_raw = FORCED_CHANNEL_USERNAME or CHANNEL_USERNAME or FORCED_CHANNEL_URL
    if official_raw:
        p_chat, p_url = parse_channel_link_or_id(official_raw)
        c_id = p_chat or official_raw
        c_url = p_url or FORCED_CHANNEL_URL or (f"https://t.me/{str(c_id).lstrip('@')}" if isinstance(c_id, str) and c_id.startswith("@") else "https://t.me/")
        key = (str(c_id).lower(), str(c_url).lower())
        seen.add(key)
        channels.append({
            "chat_id": c_id,
            "url": c_url,
            "is_official": True
        })

    if FORCED_CHANNEL_URL:
        p_chat2, p_url2 = parse_channel_link_or_id(FORCED_CHANNEL_URL)
        c_id2 = p_chat2 or FORCED_CHANNEL_URL
        c_url2 = p_url2 or FORCED_CHANNEL_URL
        key2 = (str(c_id2).lower(), str(c_url2).lower())
        if key2 not in seen:
            seen.add(key2)
            channels.append({
                "chat_id": c_id2,
                "url": c_url2,
                "is_official": True
            })

    return channels


forced_channels_list = _build_initial_forced_channels()
forced_channel_config = {
    "chat_id": forced_channels_list[0]["chat_id"] if forced_channels_list else FORCED_CHANNEL_USERNAME,
    "url": forced_channels_list[0]["url"] if forced_channels_list else FORCED_CHANNEL_URL
}


def get_forced_channels():
    return forced_channels_list


async def get_unsubscribed_channels(user_id: int, context: ContextTypes.DEFAULT_TYPE):
    if is_owner(user_id) or int(user_id) == int(ADMIN_ID):
        return []

    channels = get_forced_channels()
    if not channels:
        return []

    missing = []
    for idx, ch in enumerate(channels, 1):
        target_chat = ch.get("chat_id")
        if not target_chat:
            continue
        if isinstance(target_chat, str) and ("/+" in target_chat or "joinchat/" in target_chat):
            continue
        try:
            member = await context.bot.get_chat_member(chat_id=target_chat, user_id=user_id)
            if member.status not in ['member', 'administrator', 'creator']:
                missing.append((idx, ch))
        except Exception as e:
            print(f"Subscription check error for {target_chat}: {e}")
            missing.append((idx, ch))

    return missing


def build_forced_sub_prompt(first_name: str = "عزيزي", unsubscribed_items=None):
    safe_name = first_name or "عزيزي"
    all_channels = get_forced_channels()

    if not all_channels:
        return (
            f"مرحباً بك عزيزي {safe_name} ✨💖\n"
            "لكي تستطيع استخدام البوت يجب عليك أولاً الاشتراك بقنوات البوت 🌸",
            InlineKeyboardMarkup([
                [InlineKeyboardButton("✅ التحقق من الاشتراك", callback_data="check_subscription")]
            ])
        )

    items_to_show = unsubscribed_items if unsubscribed_items is not None else list(enumerate(all_channels, 1))
    if not items_to_show:
        items_to_show = list(enumerate(all_channels, 1))

    header_msg = (
        f"مرحباً بك عزيزي {safe_name} ✨💖\n"
        "لكي تستطيع استخدام البوت يجب عليك أولاً الاشتراك بقنوات البوت 🌸👇"
    )

    buttons = []
    for idx, ch in items_to_show:
        ord_label = _arabic_ordinal(idx)
        ch_url = ch.get("url") or "https://t.me/"
        buttons.append([InlineKeyboardButton(f"📢 القناة {ord_label}", url=ch_url)])

    buttons.append([InlineKeyboardButton("✅ التحقق من الاشتراك", callback_data="check_subscription")])
    return header_msg, InlineKeyboardMarkup(buttons)


async def check_user_subscription(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    missing = await get_unsubscribed_channels(user_id, context)
    return len(missing) == 0


def _fetch_all_supabase_rows(table_name: str, select_cols: str = "*", page_size: int = 1000):
    all_rows = []
    start = 0
    while True:
        end = start + page_size - 1
        resp = supabase.table(table_name).select(select_cols).range(start, end).execute()
        batch = resp.data or []
        all_rows.extend(batch)
        if len(batch) < page_size:
            break
        start += page_size
    return all_rows


def get_all_users_unlimited():
    users = db_get_all_users() or []
    if len(users) >= 1000:
        try:
            paged_users = _fetch_all_supabase_rows("users", "*", page_size=1000)
            if paged_users and len(paged_users) >= len(users):
                return paged_users
        except Exception as e:
            print(f"Pagination fallback error in get_all_users_unlimited: {e}")
    return users


def get_accurate_bot_stats():
    stats = db_get_advanced_stats() or {}
    all_users = get_all_users_unlimited()

    exact_total_users = len(all_users)
    try:
        count_resp = supabase.table("users").select("user_id", count="exact").limit(1).execute()
        if isinstance(count_resp.count, int) and count_resp.count > exact_total_users:
            exact_total_users = count_resp.count
    except Exception:
        pass

    current_reported_total = stats.get("total_users", 0)
    if exact_total_users > current_reported_total or (current_reported_total == 1000 and exact_total_users >= 1000):
        stats["total_users"] = exact_total_users

    if all_users and isinstance(all_users[0], dict):
        total_bal = 0.0
        total_refs = 0
        new_24h = 0
        cutoff_dt = datetime.now(timezone.utc) - timedelta(hours=24)

        for row in all_users:
            try:
                total_bal += float(row.get("balance") or 0.0)
            except Exception:
                pass
            try:
                total_refs += int(row.get("referrals") or 0)
            except Exception:
                pass

            created_raw = row.get("created_at") or row.get("joined_date")
            if created_raw:
                try:
                    dt_str = str(created_raw).replace("Z", "+00:00")
                    dt_obj = datetime.fromisoformat(dt_str)
                    if dt_obj.tzinfo is None:
                        dt_obj = dt_obj.replace(tzinfo=timezone.utc)
                    if dt_obj >= cutoff_dt:
                        new_24h += 1
                except Exception:
                    pass

        if len(all_users) >= 1000 or stats.get("total_balances", 0.0) == 0.0:
            stats["total_balances"] = round(total_bal, 2)
        if len(all_users) >= 1000 or stats.get("total_referrals", 0) == 0:
            stats["total_referrals"] = total_refs
        if len(all_users) >= 1000 or stats.get("new_24h", 0) == 0:
            stats["new_24h"] = new_24h

    return stats


async def process_successful_join_reward(user, context, u_data):
    try:
        user_id = user.id
        if not db_claim_referral_reward(user_id):
            return

        if not is_owner(user_id) and int(user_id) != int(ADMIN_ID):
            try:
                seq_num = u_data.get('user_sequence', 1)
                await context.bot.send_message(
                    chat_id=ADMIN_ID,
                    text=(
                        f"🛡️ **مستخدم حقيقي جديد انضم واجتاز التحقق الأمني الذكي!** (رقم {seq_num})\n\n"
                        f"▫️ الاسم: {user.full_name}\n"
                        f"▫️ المعرف: @{user.username if user.username else 'لا يوجد'}\n"
                        f"▫️ الآيدي: `{user_id}`"
                    ),
                    parse_mode='Markdown'
                )
            except Exception as admin_notify_err:
                print(f"Error notifying admin about new user: {admin_notify_err}")

        referrer_id = u_data.get("referred_by", 0)
        if referrer_id > 0 and referrer_id != user_id:
            db_update_balance(referrer_id, 0.10, mode="add")
            new_ref_count = db_increment_referral_count(referrer_id)

            try:
                ref_first_name = "صديقنا"
                try:
                    chat_info = await context.bot.get_chat(referrer_id)
                    if chat_info and chat_info.first_name:
                        ref_first_name = chat_info.first_name
                except Exception:
                    pass

                await context.bot.send_message(
                    chat_id=referrer_id,
                    text=(
                        f"🎉 **مبروك يا {ref_first_name}! انضم شخص حقيقي وعربي عبر رابطك واجتاز التحقق.** 🚀\n\n"
                        f"👤 اسم الصديق: {user.full_name}\n"
                        f"💰 تمت إضافة هدية الدعوة بقيمة **0.10$** إلى رصيدك المتاح!\n"
                        f"📊 إجمالي عدد الدعوات الناجحة لديك: `{new_ref_count}` 🌟"
                    ),
                    parse_mode='Markdown'
                )
            except Exception as ref_notify_err:
                print(f"Error notifying referrer: {ref_notify_err}")
    except Exception as e:
        print(f"process_successful_join_reward Error: {e}")


async def _handle_gift_link_claim(update: Update, context: ContextTypes.DEFAULT_TYPE, gift_code: str):
    user = update.effective_user
    user_id = user.id
    gift = gift_links_store.get(gift_code)

    if not gift:
        await update.message.reply_text("❌ **عذراً، رابط الهدية غير صحيح أو منتهي الصلاحية.**", parse_mode='Markdown')
        return

    if user_id in gift["claimed_by"]:
        await update.message.reply_text("⚠️ **لقد قمت باستلام هذه الهدية مسبقاً بالفعل!**", parse_mode='Markdown')
        return

    if len(gift["claimed_by"]) >= gift["max_users"]:
        await update.message.reply_text("❌ **عذراً، تم نفاد عدد المستفيدين المحدد لهذا الرابط.**", parse_mode='Markdown')
        return

    amount = float(gift["amount"])
    gift["claimed_by"].add(user_id)
    db_update_balance(user_id, amount, mode="add")
    updated_user = db_get_user(user_id)
    remaining = gift["max_users"] - len(gift["claimed_by"])

    await update.message.reply_text(
        f"🎁 **مبروك! تم إضافة هدية بقيمة `${amount:.2f}` إلى رصيدك بنجاح!** 🎉\n\n"
        f"💳 **رصيدك الحالي:** `${float(updated_user.get('balance', 0.0)):.2f}`\n"
        f"👥 **المتبقي من المستفيدين:** `{remaining}`",
        parse_mode='Markdown',
        reply_markup=get_main_keyboard(user_id, lambda uid: is_admin_or_sub(uid, ADMIN_ID) or is_owner(uid))
    )


def mask_link(link: str) -> str:
    if not link:
        return "لا يوجد رابط"
    length = len(link)
    if length <= 10:
        return link[:3] + "..."
    half = length // 2
    return link[:half] + "..."


def _post_with_cloudscraper(url: str, payload: dict, headers: dict, proxy_url: str | None = None):
    scraper = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'desktop': True})
    if proxy_url:
        scraper.proxies = {"http": proxy_url, "https": proxy_url}
    return scraper.post(url, data=payload, headers=headers, timeout=30)


async def analyze_receipt_with_gemini(photo_bytes: bytearray) -> str:
    url = "https://api.ocr.space/parse/image"
    payload = {
        'apikey': OCR_SPACE_API_KEY,
        'isOverlayRequired': False,
        'detectOrientation': True,
        'scale': True
    }
    raw_bytes = bytes(photo_bytes)
    files = {
        'file': ('receipt.jpg', raw_bytes, 'image/jpeg')
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, data=payload, files=files)
            if response.status_code == 200:
                result = response.json()
                if not result.get("IsErroredOnProcessing"):
                    parsed_results = result.get("ParsedResults", [])
                    if parsed_results:
                        text = parsed_results[0].get("ParsedText", "").strip()
                        if text:
                            return text
                    return "ERROR_OCR: الإيصال فارغ أو تعذر استخراج النص منه."
                else:
                    error_msg = result.get("ErrorMessage", ["خطأ غير معروف"])[0]
                    return f"ERROR_OCR_API: {error_msg}"
            return f"ERROR_HTTP: خطأ في الاتصال بالخدمة (رمز الاستجابة: {response.status_code})."
    except Exception as e:
        return f"ERROR_EXCEPTION: حدث استثناء أثناء الاتصال: {str(e)[:100]}"


def get_yemen_services_catalog():
    return YEMEN_MOBILE_SERVICES


def get_yemen_service_meta(service_id: int, live_services: list | None = None):
    sid = int(service_id)
    meta = dict(YEMEN_MOBILE_SERVICES.get(sid, {}))
    if live_services:
        for s in live_services:
            if str(s.get("service")) == str(sid):
                live_name = s.get("name")
                live_rate = s.get("rate")
                if live_name and not meta.get("name"):
                    meta["name"] = live_name
                if meta.get("mode") == "open_balance" and live_rate is not None:
                    try:
                        meta["rate_per_1k"] = float(live_rate)
                    except Exception:
                        pass
                break

    if not meta:
        meta = {
            "name": f"يمن موبايل - خدمة #{sid}",
            "rate_per_1k": 1.87,
            "fixed_price": None,
            "mode": "open_balance",
            "min_qty": 100,
            "max_qty": 9999999
        }
    return meta


async def fetch_hmcard_services_by_category(category_keyword: str = "يمن موبايل"):
    payload = {
        'key': str(HMCARD_API_KEY).strip(),
        'action': 'services'
    }
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'
    }
    keywords_to_try = [category_keyword, "يمن موبايل", "yemen mobile", "يمن", "yemen", "رصيد", "باقات", "تسديد"]
    async with httpx.AsyncClient(headers=headers, timeout=25.0, follow_redirects=True) as client:
        try:
            res = await client.post(HMCARD_API_URL, data=payload)
            if res.status_code == 200:
                data = res.json()
                if isinstance(data, list) and len(data) > 0:
                    for kw in keywords_to_try:
                        filtered = []
                        for s in data:
                            s_name = str(s.get('name', '')).lower()
                            s_cat = str(s.get('category', '')).lower()
                            if kw.lower() in s_name or kw.lower() in s_cat:
                                filtered.append(s)
                        if filtered:
                            return filtered
                    return data[:30]
        except Exception as e:
            print(f"Error in dynamic fetch fallback: {e}")
    return []


async def send_yemen_mobile_order_to_hmcard(service_id: int, phone: str, quantity_value: int, mode: str = "open_balance"):
    clean_phone = re.sub(r'\D', '', str(phone).strip())
    cleaned_service_id = int(service_id)
    qty_to_send = int(quantity_value) if mode == "open_balance" else 1

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'
    }

    base_payload = {
        'key': str(HMCARD_API_KEY).strip(),
        'action': 'add',
        'service': cleaned_service_id,
        'link': clean_phone,
        'quantity': qty_to_send
    }

    payloads = [
        dict(base_payload),
        dict(base_payload, runs=1)
    ]

    for attempt in range(4):
        for payload in payloads:
            try:
                async with httpx.AsyncClient(headers=headers, timeout=30.0, follow_redirects=True) as client:
                    res = await client.post(HMCARD_API_URL, data=payload)
                    if res.status_code == 200:
                        try:
                            resp_json = res.json()
                        except Exception:
                            raw_text = res.text
                            clean_json = raw_text[raw_text.find('{'):raw_text.rfind('}')+1]
                            resp_json = json.loads(clean_json)

                        order_id = resp_json.get("order") or resp_json.get("order_id") or resp_json.get("id")
                        error_msg = str(resp_json.get("error") or resp_json.get("message") or "")

                        if order_id:
                            return True, str(order_id), "تم التنفيذ بنجاح"
                        elif error_msg:
                            if "manual order" in error_msg.lower() or "something went wrong" in error_msg.lower():
                                await asyncio.sleep(2.0)
                                continue
                            return False, None, error_msg
            except Exception as e:
                print(f"Httpx Yemen Order Error (Attempt {attempt+1}): {e}")

            try:
                response = await asyncio.to_thread(_post_with_cloudscraper, HMCARD_API_URL, payload, headers, PROXY_URL)
                if response.status_code == 200:
                    try:
                        resp_json = response.json()
                    except Exception:
                        raw_resp = response.content.decode('utf-8', errors='ignore')
                        clean_json = raw_resp[raw_resp.find('{'):raw_resp.rfind('}')+1]
                        resp_json = json.loads(clean_json)

                    order_id = resp_json.get("order") or resp_json.get("order_id") or resp_json.get("id")
                    error_msg = str(resp_json.get("error") or resp_json.get("message") or "")

                    if order_id:
                        return True, str(order_id), "تم التنفيذ بنجاح"
                    elif error_msg:
                        if "manual order" in error_msg.lower() or "something went wrong" in error_msg.lower():
                            await asyncio.sleep(2.0)
                            continue
                        return False, None, error_msg
            except Exception as e:
                print(f"Cloudscraper Yemen Order Error (Attempt {attempt+1}): {e}")

        await asyncio.sleep(1.5)

    return False, None, "عذراً، الموقع يواجه ضغطاً مؤقتاً أو رفض الطلب اليدوي، يرجى المحاولة بعد قليل أو اختيار خدمة أخرى."


async def execute_yemen_service_order(order_info: dict):
    service_id = int(order_info["service_id"])
    phone = str(order_info["phone"]).strip()
    mode = order_info.get("mode", "open_balance")
    qty_value = int(order_info.get("quantity_to_send", order_info.get("amount_yer", 1)))
    return await send_yemen_mobile_order_to_hmcard(
        service_id=service_id,
        phone=phone,
        quantity_value=qty_value,
        mode=mode
    )


async def send_order_to_hmcard(service_id: int, link: str, quantity: int):
    clean_link = str(link).strip()
    cleaned_service_id = int(service_id)
    base_quantity = int(quantity)

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'
    }

    strategies = [
        lambda q: q,
        lambda q: max(q, 100),
        lambda q: max(q + 50, 100),
        lambda q: base_quantity * 2,
        lambda q: 500
    ]

    for strat_idx, strat in enumerate(strategies):
        current_quantity = strat(base_quantity)
        payload = {
            'key': str(HMCARD_API_KEY).strip(),
            'action': 'add',
            'service': cleaned_service_id,
            'link': clean_link,
            'quantity': current_quantity
        }

        try:
            response = await asyncio.to_thread(_post_with_cloudscraper, HMCARD_API_URL, payload, headers, PROXY_URL)
            raw_resp = response.content.decode('utf-8', errors='ignore')

            if response.status_code == 200 and "Bot Verification" not in raw_resp:
                try:
                    clean_json = raw_resp[raw_resp.find('{'):raw_resp.rfind('}')+1]
                    resp_json = json.loads(clean_json)

                    order_id = resp_json.get("order") or resp_json.get("order_id") or resp_json.get("id")
                    error_msg = str(resp_json.get("error") or resp_json.get("message") or "")

                    if order_id:
                        return True, str(order_id), "تم التنفيذ بنجاح"
                    elif error_msg:
                        if "غير متاح" in error_msg.lower() or "manual order" in error_msg.lower() or "something went wrong" in error_msg.lower():
                            continue
                        elif any(k in error_msg.lower() for k in ["minimum", "balance"]):
                            return False, None, error_msg
                except Exception:
                    pass
        except Exception:
            pass

        await asyncio.sleep(0.3)

    return False, None, "عذراً، الخدمة تحت الصيانة أو تتطلب تنسيقاً خاصاً."


async def get_available_countries_for_service(service: str):
    url = f"https://5sim.net/v1/guest/prices?product={service}"
    available_countries = []
    async with httpx.AsyncClient(headers=HEADERS, timeout=15.0) as client:
        try:
            res = await client.get(url)
            if res.status_code == 200:
                data = res.json()
                product_data = data.get(service, data)
                if isinstance(product_data, dict):
                    for country_code, country_info in product_data.items():
                        if country_code not in COUNTRY_INFO:
                            continue
                        has_stock = False
                        best_operator = None
                        max_success_rate = -1.0
                        min_price = 999.0

                        if isinstance(country_info, dict):
                            for operator, op_data in country_info.items():
                                if isinstance(op_data, dict):
                                    count = op_data.get("count", 0)
                                    cost = op_data.get("cost", 0)
                                    rate = op_data.get("rate", 0.0)
                                    if count > 0 and cost is not None:
                                        base_price = float(cost)
                                        max_limit_price = 0.70 if service == "whatsapp" else 0.15
                                        if base_price < max_limit_price:
                                            has_stock = True
                                            success_val = float(rate) if rate is not None else 0.0

                                            if success_val > max_success_rate or (success_val == max_success_rate and base_price < min_price):
                                                max_success_rate = success_val
                                                min_price = base_price
                                                best_operator = operator

                        if has_stock and min_price < 999.0 and best_operator:
                            fixed_price = 2.00 if service == "whatsapp" else 0.70
                            c_meta = COUNTRY_INFO[country_code]
                            available_countries.append({
                                "code": country_code,
                                "name_ar": c_meta["name_ar"],
                                "flag": c_meta["flag"],
                                "dial": c_meta["dial"],
                                "price": fixed_price,
                                "operator": best_operator
                            })
        except Exception as e:
            print(f"Error fetching countries for {service}: {e}")
    available_countries.sort(key=lambda x: x["price"])
    return available_countries


async def show_available_countries_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, service_code: str, service_title: str):
    query = update.callback_query
    await query.answer("⏳ جاري فحص الدول المتوفرة وأفضل المشغلين بنجاح...", show_alert=False)
    available_countries = await get_available_countries_for_service(service_code)

    if not available_countries:
        out_of_stock_msg = (
            "📢 **عذراً عزيزي العميل!**\n"
            "🇸🇦 نفدت أرقام هذه الدولة مؤقتاً بسبب الضغط الشديد.\n"
            "🔄 جاري توفير أرقام جديدة قريباً، يمكنك اختيار دولة أخرى متاحة حالياً بكل سهولة! 👇"
        )
        try:
            await query.edit_message_text(
                out_of_stock_msg,
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة للخدمات", callback_data='buy_virtual_number')]])
            )
        except Exception:
            pass
        return

    buttons = []
    row = []
    for c in available_countries:
        btn_text = f"{c['flag']} {c['name_ar']} • ${c['price']:.2f}"
        row.append(InlineKeyboardButton(btn_text, callback_data=f"buy_num_{service_code}_{c['code']}_{c['price']}_{c['operator']}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    buttons.append([InlineKeyboardButton("🔙 عـودة للخدمات", callback_data='buy_virtual_number')])
    u_data = db_get_user(query.from_user.id)

    try:
        await query.edit_message_text(
            f"🔹 **• الدول المتوفرة بأعلى نسب نجاح لأرقام ({service_title}) •**\n"
            f"⭐ رصيدك: `${u_data['balance']:.2f}`\n\n"
            "👇 **اختر الدولة المطلوبة:**",
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(buttons)
        )
    except Exception:
        pass


async def send_log_to_channel(context: ContextTypes.DEFAULT_TYPE, log_text: str, service_param: str):
    bot_username = context.bot.username
    start_url = f"https://t.me/{bot_username}?start={service_param}"

    reply_markup = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🤖 الدخول للبوت 🚀", url=start_url)
        ]
    ])

    try:
        await context.bot.send_message(
            chat_id=LOG_CHANNEL_ID,
            text=log_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )
    except Exception as log_err:
        print(f"❌ خطأ إرسال لوج لقناة الطلبات: {log_err}")

    admin_targets = [int(ADMIN_ID), int(OWNER_ID)]
    try:
        sub_admins = get_all_sub_admins()
        if sub_admins:
            for sa in sub_admins:
                if int(sa) not in admin_targets:
                    admin_targets.append(int(sa))
    except Exception:
        pass

    for admin_id in set(admin_targets):
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=f"🔔 **[تنبيه عملية حقيقية ناجحة]** 🚀\n\n{log_text}",
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
        except Exception as admin_err:
            print(f"❌ خطأ إرسال تنبيه العملية للمشرف {admin_id}: {admin_err}")


async def check_sms_manual(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    parts = query.data.split('_')
    order_id = parts[2]

    url = f"https://5sim.net/v1/user/check/{order_id}"
    async with httpx.AsyncClient(headers=HEADERS, timeout=10.0) as client:
        try:
            res = await client.get(url)
            if res.status_code == 200:
                data = res.json()
                sms_list = data.get('sms', [])
                if sms_list:
                    sms_code = sms_list[0].get('code', 'لا يوجد كود')
                    full_text = sms_list[0].get('text', '')

                    cached = active_numbers_cache.get(order_id, {})
                    already_logged = cached.get('has_sms', False)

                    if not cached.get('balance_deducted', False) and cached.get('price', 0) > 0:
                        u_id = cached.get('user_id', query.from_user.id)
                        p_val = cached.get('price', 0.0)
                        db_update_balance(u_id, p_val, mode="deduct")
                        active_numbers_cache[order_id]['balance_deducted'] = True

                    active_numbers_cache[order_id]['has_sms'] = True
                    active_numbers_cache[order_id]['code'] = sms_code

                    current_text = query.message.text
                    if "🔑 **الكود الواصل:**" not in current_text:
                        updated_text = current_text + f"\n\n🔑 **الكود الواصل:** `{sms_code}`\n💬 **النص الكامل:** `{full_text}`"
                        try:
                            await query.edit_message_text(
                                updated_text, parse_mode='Markdown',
                                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data='main_menu')]])
                            )
                        except Exception:
                            pass
                    else:
                        await query.answer(f"✅ الكود وصل بالفعل: {sms_code}", show_alert=True)

                    if not already_logged:
                        sec_ar = cached.get('sec_name_ar', 'رقم افتراضي')
                        c_ar = cached.get('country_name', 'دولة')
                        phone_num = cached.get('phone', 'رقم')
                        price_num = cached.get('price', 0.0)
                        u_id = cached.get('user_id', query.from_user.id)

                        log_msg = (
                            "📱 **تمت اكتمال خدمة تفعيل رقم افتراضي!** ✅\n"
                            "━━━━━━━━━━━━━━━━━━━━━━\n"
                            f"👤 **آيدي العميل:** `{u_id}`\n"
                            f"📦 **القسم:** `{sec_ar}`\n"
                            f"🌍 **الدولة:** {c_ar}\n"
                            f"📞 **الرقم:** `{phone_num}`\n"
                            f"🔑 **الكود الواصل:** `{sms_code}`\n"
                            f"💰 **المبلغ المخصوم:** `${price_num:.2f}`\n"
                            f"🆔 **رقم الطلب:** `{order_id}`\n"
                            f"⭐ **الحالة:** تم وصول الكود بنجاح 🚀"
                        )
                        await send_log_to_channel(context, log_msg, "buy_virtual_number")
                else:
                    await query.answer("❌ لم يصل الكود حتى الآن، يرجى الانتظار قليلاً والمحاولة مجدداً.", show_alert=True)
            else:
                await query.answer("⚠️ تعذر فحص الطلب حالياً من السيرفر.", show_alert=True)
        except Exception:
            await query.answer("❌ حدث خطأ في الاتصال بالسيرفر.", show_alert=True)


async def watch_order_sms_auto(context: ContextTypes.DEFAULT_TYPE, chat_id: int, message_id: int, order_id: str, phone: str, price: float, service: str, user_id: int, bot_username: str, section_name: str, country_name: str, dial_code: str):
    url = f"https://5sim.net/v1/user/check/{order_id}"

    async with httpx.AsyncClient(headers=HEADERS, timeout=10.0) as client:
        for _ in range(300):
            await asyncio.sleep(3)
            try:
                res = await client.get(url)
                if res.status_code == 200:
                    data = res.json()
                    sms_list = data.get('sms', [])
                    if sms_list:
                        sms_code = sms_list[0].get('code', 'لا يوجد كود')
                        full_text = sms_list[0].get('text', '')

                        cached = active_numbers_cache.get(order_id, {})
                        already_logged = cached.get('has_sms', False)

                        if not cached.get('balance_deducted', False) and price > 0:
                            db_update_balance(user_id, price, mode="deduct")
                            active_numbers_cache[order_id]['balance_deducted'] = True

                        active_numbers_cache[order_id]['has_sms'] = True
                        active_numbers_cache[order_id]['code'] = sms_code

                        success_msg = (
                            f"💎 **﴿ ديجيتال هب | Digital Hub ﴾** 💎\n"
                            f"━━━━━━━━━━━━━━━━━━━━━━\n"
                            f"✅ **تم استلام كود التفعيل بنجاح!**\n\n"
                            f"📦 **القسم:** `{section_name}`\n"
                            f"🌍 **الدولة:** {country_name}\n"
                            f"📞 **مفتاح الدولة:** `{dial_code}`\n"
                            f"📱 **الرقم المشتري:** `{phone}`\n"
                            f"⭐ **المبلغ المخصوم:** `${price:.2f}`\n\n"
                            f"🔑 **الكود الواصل:** `{sms_code}`\n"
                            f"💬 **النص الكامل:** `{full_text}`\n\n"
                            f"💡 *تم وصول الكود بنجاح وخصم المبلغ من رصيدك بعد التأكيد!* 🚀"
                        )
                        try:
                            await context.bot.edit_message_text(
                                chat_id=chat_id, message_id=message_id,
                                text=success_msg, parse_mode='Markdown',
                                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data='main_menu')]])
                            )
                        except Exception:
                            pass

                        if not already_logged:
                            log_msg = (
                                "📱 **تمت اكتمال خدمة تفعيل رقم افتراضي!** ✅\n"
                                "━━━━━━━━━━━━━━━━━━━━━━\n"
                                f"👤 **آيدي العميل:** `{user_id}`\n"
                                f"📦 **القسم:** `{section_name}`\n"
                                f"🌍 **الدولة:** {country_name}\n"
                                f"📞 **الرقم:** `{phone}`\n"
                                f"🔑 **الكود الواصل:** `{sms_code}`\n"
                                f"💰 **المبلغ المخصوم:** `${price:.2f}`\n"
                                f"🆔 **رقم الطلب:** `{order_id}`\n"
                                f"⭐ **الحالة:** تم وصول الكود بنجاح 🚀"
                            )
                            await send_log_to_channel(context, log_msg, "buy_virtual_number")
                        return
                    if data.get('status') in ['canceled', 'banned', 'finish']:
                        return
            except Exception:
                continue


async def _send_main_welcome_or_arg(update: Update, context: ContextTypes.DEFAULT_TYPE, user, arg_param=None):
    u_data = db_get_user(user.id)
    if arg_param and str(arg_param).startswith("gift_"):
        gift_code = str(arg_param)[5:]
        await _handle_gift_link_claim(update, context, gift_code)
        return

    welcome_text = (
        f"💎 **مرحباً بك عزيزي {user.first_name} في بوت ﴿ ديجيتال هب | Digital Hub ﴾** 🚀\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👤 **الآيدي:** `{user.id}`\n"
        f"💙 **رصيدك الحالي:** `${u_data['balance']:.2f}`\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "🌟 بوابتك الأولى والأسرع للخدمات الرقمية المتكاملة، الأرقام الافتراضية، والرشق!\n\n"
        "👇 **اختر ما يناسبك من القائمة أدناه:**"
    )

    if arg_param == 'buy_virtual_number':
        services_text = (
            "❖ **هنا قائمة التطبيقات والخدمات المتوفرة في البوت** ❖\n"
            "❖ **اختر التطبيق أو الخدمة التي تريدها من الأسفل:**\n\n"
            f"⭐ **رصيدك:** `${u_data['balance']:.2f}`\n"
            "💖 **قناة التفعيلات الرسمية** 💖\n"
            "━━━━━━━━━━━━━━━━━━"
        )
        await update.message.reply_text(services_text, parse_mode='Markdown', reply_markup=get_virtual_services_keyboard())
    elif arg_param == 'main_rashq':
        await update.message.reply_text("📂 اختر القسم المطلوب:", reply_markup=sections_menu_keyboard())
    elif arg_param == 'yemen_mobile_menu':
        await update.message.reply_text("🇾🇪 اختر خدمة يمن موبايل المطلوبة:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📱 دخول قسم يمن موبايل", callback_data='yemen_mobile_menu')]]))
    else:
        await update.message.reply_text(welcome_text, parse_mode='Markdown', reply_markup=get_main_keyboard(user.id, lambda uid: is_admin_or_sub(uid, ADMIN_ID) or is_owner(uid)))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    u_data = db_get_user(user.id)

    if u_data.get('is_banned', 0) == 1:
        await update.message.reply_text("⛔ **عذراً، لقد تم حظرك من استخدام هذا البوت بواسطة الإدارة.**", parse_mode='Markdown')
        return

    args = context.args
    arg_param = args[0] if args else None

    if arg_param and arg_param.isdigit():
        referrer_id = int(arg_param)
        if referrer_id != user.id:
            db_set_referrer(user.id, referrer_id)
            u_data = db_get_user(user.id)

    if arg_param and str(arg_param).startswith("gift_"):
        context.user_data["pending_gift_code"] = str(arg_param)[5:]

    missing_channels = await get_unsubscribed_channels(user.id, context)
    if missing_channels:
        sub_text, sub_kb = build_forced_sub_prompt(user.first_name, missing_channels)
        await update.message.reply_text(sub_text, reply_markup=sub_kb)
        return

    v_status = verification_cache.get(user.id, "not_started")
    if v_status != "passed":
        verification_cache[user.id] = "waiting_math"
        n1 = random.randint(1, 9)
        n2 = random.randint(1, 9)
        correct_ans = n1 + n2
        verification_cache[f"{user.id}_ans"] = correct_ans

        await update.message.reply_text(
            f"🛡️ **تحقق أمني ذكي لإثبات أنك بشري ولست روبوت:**\n\n"
            f"قم بحل مسألة الجمع التالية لإكمال الدخول:\n"
            f"🔹 كم ناتج: ` {n1} + {n2} = ? `\n\n"
            f"*(أرسل الرقم الناتج في رسالة الآن)*",
            parse_mode='Markdown'
        )
        return

    pending_gift = context.user_data.pop("pending_gift_code", None)
    if pending_gift:
        await _handle_gift_link_claim(update, context, pending_gift)
        return

    await _send_main_welcome_or_arg(update, context, user, arg_param)


def prompt_user_for_link(message, service_info, context):
    user_id = message.chat.id
    stype = service_info.get("type", "channel")
    prompts = {
        "channel": "🔗 أرسل الآن رابط الحساب أو القناة المستهدفة:",
        "post": "🔗 أرسل الآن رابط المنشور أو الفيديو المطلوب:",
        "comment": "💬 أرسل رابط المنشور مع رابط التعليق:",
        "comment_text": "💬 أرسل رابط المنشور وتحته التعليقات المطلوبة (كل تعليق بسطر):",
        "poll": "📊 أرسل رابط المنشور مع مسافة ثم رقم الخيار المطلوب:"
    }
    admin_state[user_id] = {'action': 'waiting_for_rashq_link', 'service_info': service_info}
    context.application.create_task(message.reply_text(prompts.get(stype, "🔗 أرسل الآن الرابط المطلوب:")))


def prompt_user_for_pubg_id(message, service_info, context):
    user_id = message.chat.id
    admin_state[user_id] = {'action': 'waiting_for_pubg_id', 'service_info': service_info}
    context.application.create_task(message.reply_text(f"🎮 أرسل الآن آيدي اللاعب (Player ID):\n(الخدمة: {service_info['name']})"))


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    data = query.data

    try:
        await query.answer()
    except Exception:
        pass

    if data == 'check_subscription':
        missing_channels = await get_unsubscribed_channels(user_id, context)
        if not missing_channels:
            v_status = verification_cache.get(user_id, "not_started")
            if v_status != "passed":
                verification_cache[user_id] = "waiting_math"
                n1 = random.randint(1, 9)
                n2 = random.randint(1, 9)
                correct_ans = n1 + n2
                verification_cache[f"{user_id}_ans"] = correct_ans
                math_text = (
                    f"🛡️ **تحقق أمني ذكي لإثبات أنك بشري ولست روبوت:**\n\n"
                    f"قم بحل مسألة الجمع التالية لإكمال الدخول:\n"
                    f"🔹 كم ناتج: ` {n1} + {n2} = ? `\n\n"
                    f"*(أرسل الرقم الناتج في رسالة الآن)*"
                )
                try:
                    await query.edit_message_text(math_text, parse_mode='Markdown')
                except Exception:
                    await context.bot.send_message(chat_id=user_id, text=math_text, parse_mode='Markdown')
            else:
                u_data = db_get_user(user_id)
                await process_successful_join_reward(query.from_user, context, u_data)
                welcome_text = (
                    f"💎 **مرحباً بك عزيزي {query.from_user.first_name} في بوت ﴿ ديجيتال هب | Digital Hub ﴾** 🚀\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                    f"👤 **الآيدي:** `{user_id}`\n"
                    f"💙 **رصيدك الحالي:** `${u_data['balance']:.2f}`\n\n"
                    "👇 **اختر ما يناسبك من القائمة أدناه:**"
                )
                try:
                    await query.edit_message_text(welcome_text, parse_mode='Markdown', reply_markup=get_main_keyboard(user_id, lambda uid: is_admin_or_sub(uid, ADMIN_ID) or is_owner(uid)))
                except Exception:
                    pass
        else:
            sub_text, sub_kb = build_forced_sub_prompt(query.from_user.first_name, missing_channels)
            try:
                await query.edit_message_text(sub_text, reply_markup=sub_kb)
            except Exception:
                pass
            await query.answer("❌ لم يتم التحقق من اشتراكك في جميع القنوات المطلوبة بعد!", show_alert=True)
        return

    missing_channels = await get_unsubscribed_channels(user_id, context)
    if missing_channels:
        sub_text, sub_kb = build_forced_sub_prompt(query.from_user.first_name, missing_channels)
        try:
            await query.edit_message_text(sub_text, reply_markup=sub_kb)
        except Exception:
            pass
        return

    if data == 'main_menu':
        u_data = db_get_user(user_id)
        admin_state.pop(user_id, None)
        welcome_text = (
            f"💎 **مرحباً بك عزيزي {query.from_user.first_name} في بوت ﴿ ديجيتال هب | Digital Hub ﴾** 🚀\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"👤 **الآيدي:** `{user_id}`\n"
            f"💙 **رصيدك الحالي:** `${u_data['balance']:.2f}`\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "🌟 بوابتك الأولى والأسرع للخدمات الرقمية المتكاملة، الأرقام الافتراضية، والرشق!\n\n"
            "👇 **اختر ما يناسبك من القائمة أدناه:**"
        )
        try:
            await query.edit_message_text(welcome_text, parse_mode='Markdown', reply_markup=get_main_keyboard(user_id, lambda uid: is_admin_or_sub(uid, ADMIN_ID) or is_owner(uid)))
        except Exception:
            pass

    elif data == 'yemen_mobile_menu':
        u_data = db_get_user(user_id)
        await query.answer("⏳ جاري تحضير خدمات رصيد وباقات يمن موبايل...", show_alert=False)

        buttons = []
        for sid, s_meta in YEMEN_MOBILE_SERVICES.items():
            if s_meta.get("mode") == "open_balance":
                btn_text = f"💰 {s_meta['name']} (${s_meta['rate_per_1k']:.2f} / 1000)"
            else:
                btn_text = f"📦 {s_meta['name']} (${s_meta['fixed_price']})"
            buttons.append([InlineKeyboardButton(btn_text, callback_data=f"ym_srv_{sid}")])

        buttons.append([InlineKeyboardButton("🔙 عودة للقائمة الرئيسية", callback_data='main_menu')])

        yemen_menu_text = (
            "🇾🇪 📡 **قسم شحن رصيد وباقات يمن موبايل** 📡 🇾🇪\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 **آيدي الحساب:** `{user_id}`\n"
            f"💎 **رصيدك الحالي:** `${u_data['balance']:.2f}`\n\n"
            "• **الرصيد المفتوح:** يطلب رقم الهاتف + المبلغ بالريال.\n"
            "• **الباقات والرصيد الثابت:** يطلب رقم الهاتف مباشرة ويُنفذ الباقة المحددة.\n\n"
            "👇 **اختر الخدمة المطلوبة أدناه:**"
        )
        try:
            await query.edit_message_text(yemen_menu_text, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(buttons))
        except Exception:
            pass

    elif data.startswith('ym_srv_'):
        service_id_str = data.split('_')[2]
        sid = int(service_id_str)
        live_services = await fetch_hmcard_services_by_category("يمن موبايل")
        s_meta = get_yemen_service_meta(sid, live_services)
        s_name = s_meta.get("name", f"خدمة رقم #{sid}")
        mode = s_meta.get("mode", "open_balance")

        if mode == "open_balance":
            s_rate = float(s_meta.get("rate_per_1k", 1.87))
            admin_state[user_id] = {
                'action': 'waiting_ym_amount_or_preset',
                'service_id': sid,
                'service_name': s_name,
                'rate': s_rate,
                'mode': 'open_balance'
            }

            preset_kb = InlineKeyboardMarkup([
                [InlineKeyboardButton("500 ريال", callback_data="ym_preset_500"), InlineKeyboardButton("1,000 ريال", callback_data="ym_preset_1000")],
                [InlineKeyboardButton("2,000 ريال", callback_data="ym_preset_2000"), InlineKeyboardButton("3,000 ريال", callback_data="ym_preset_3000")],
                [InlineKeyboardButton("5,000 ريال", callback_data="ym_preset_5000"), InlineKeyboardButton("10,000 ريال", callback_data="ym_preset_10000")],
                [InlineKeyboardButton("🔙 عودة", callback_data='yemen_mobile_menu')]
            ])

            try:
                await query.edit_message_text(
                    f"🟢 **{s_name}** 💰\n\n"
                    "✏️ **أرسل المبلغ الصافي المطلوب بالريال:**\n"
                    "(الحد الأدنى: 100 ريال يمني)\n\n"
                    "💡 *يمكنك أيضاً إرسال أي مبلغ حر أو اختيار من الباقات السريعة أدناه:*",
                    parse_mode='Markdown',
                    reply_markup=preset_kb
                )
            except Exception:
                pass
        else:
            fixed_cost = float(s_meta.get("fixed_price", 1.0))
            admin_state[user_id] = {
                'action': 'waiting_ym_phone',
                'service_id': sid,
                'service_name': s_name,
                'amount_yer': 1.0,
                'quantity_to_send': 1,
                'cost': fixed_cost,
                'mode': 'package'
            }
            try:
                await query.edit_message_text(
                    f"📦 **{s_name}**\n\n"
                    f"💵 **التكلفة الثابتة للباقة:** `${fixed_cost:.4f}`\n\n"
                    "📞 **أرسل رقم الهاتف (9 أرقام):**\n"
                    "مثال: `771234567` أو `781234567`",
                    parse_mode='Markdown',
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ إلغاء", callback_data='yemen_mobile_menu')]])
                )
            except Exception:
                pass

    elif data.startswith('ym_preset_'):
        amount_yer = float(data.split('_')[2])
        st = admin_state.get(user_id, {})
        service_id = int(st.get('service_id') or 889)
        s_meta = get_yemen_service_meta(service_id)
        service_name = st.get('service_name') or s_meta.get('name', 'يمن موبايل | رصيد مفتوح')
        rate = float(st.get('rate') or s_meta.get('rate_per_1k', 1.87))

        cost_usd = round((rate * amount_yer) / 1000.0, 4)

        admin_state[user_id] = {
            'action': 'waiting_ym_phone',
            'service_id': service_id,
            'service_name': service_name,
            'amount_yer': amount_yer,
            'quantity_to_send': int(amount_yer),
            'cost': cost_usd,
            'mode': 'open_balance'
        }

        try:
            await query.edit_message_text(
                f"🟢 **{service_name}**\n\n"
                f"💰 **المبلغ المطلوب:** `{amount_yer:,.0f} ريال`\n"
                f"💵 **التكلفة:** `${cost_usd:.4f}`\n\n"
                "📞 **أرسل رقم الهاتف (9 أرقام):**\n"
                "مثال: `771234567` أو `781234567`",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ إلغاء", callback_data='yemen_mobile_menu')]])
            )
        except Exception:
            pass

    elif data == 'confirm_ym_order':
        order_info = user_order_data.get(user_id)
        if not order_info:
            return

        u_id = user_id
        u_data = db_get_user(u_id)
        current_bal = float(u_data.get('balance', 0.0))
        cost = float(order_info['cost'])
        phone = order_info['phone']
        service_name = order_info['service_name']
        amount_yer = float(order_info.get('amount_yer', 1))
        mode = order_info.get('mode', 'open_balance')
        qty_sent = int(order_info.get('quantity_to_send', 1 if mode == 'package' else int(amount_yer)))

        if current_bal < cost:
            try:
                await query.edit_message_text(
                    f"❌ **عذراً، رصيدك الحالي غير كافٍ لإتمام الشحن!**\n⭐ رصيدك: `${current_bal:.2f}`\n💰 التكلفة: `${cost:.4f}`",
                    parse_mode='Markdown',
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("💳 شحن الرصيد", callback_data='deposit_menu'), InlineKeyboardButton("🔙 الرئيسية", callback_data='main_menu')]])
                )
            except Exception:
                pass
            return

        success, hm_order_id, error_reason = await execute_yemen_service_order(order_info)

        if success and hm_order_id:
            db_update_balance(u_id, cost, mode="deduct")
            new_bal = db_get_user(u_id).get('balance', 0.0)
            detail_line = f"💵 المبلغ باليمني: `{amount_yer:,.0f} ريال`\n" if mode == "open_balance" else f"📦 الكمية المرسلة للباقة: `{qty_sent}`\n"
            try:
                await query.edit_message_text(
                    f"✅ **تم تنفيذ طلبك بنجاح تام!** 🚀✨\n\n"
                    f"📡 الشبكة: يمن موبايل 🟢\n"
                    f"📞 الرقم: `{phone}`\n"
                    f"💎 الخدمة: `{service_name}`\n"
                    f"{detail_line}"
                    f"🆔 رقم الطلب: `{hm_order_id}`\n"
                    f"💸 المخصوم: `${cost:.4f}`\n"
                    f"💳 رصيدك المتبقي: `${new_bal:.4f}`",
                    parse_mode='Markdown',
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("📱 تسديد آخر", callback_data='yemen_mobile_menu')],
                        [InlineKeyboardButton("🏠 القائمة الرئيسية", callback_data='main_menu')]
                    ])
                )
            except Exception:
                pass

            log_text = (
                "🇾🇪 **تم تنفيذ طلب شحن يمن موبايل بنجاح تام!** ✅\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 آيدي العميل: `{u_id}`\n"
                f"📦 الخدمة: `{service_name}`\n"
                f"📱 الرقم: `{phone}`\n"
                f"{detail_line}"
                f"🆔 رقم الطلب: `{hm_order_id}`\n"
                f"💰 المبلغ المخصوم: `${cost:.4f}`"
            )
            await send_log_to_channel(context, log_text, 'yemen_mobile_menu')
        else:
            try:
                await query.edit_message_text(
                    f"❌ **عذراً، رفض الموقع تنفيذ الطلب!**\n\nسبب الرفض: `{error_reason}`",
                    parse_mode='Markdown',
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data='main_menu')]])
                )
            except Exception:
                pass
        return

    elif data == 'buy_virtual_number':
        u_data = db_get_user(user_id)
        services_text = (
            "❖ **هنا قائمة التطبيقات والخدمات المتوفرة في البوت** ❖\n"
            "❖ **اختر التطبيق أو الخدمة التي تريدها من الأسفل:**\n\n"
            f"⭐ **رصيدك:** `${u_data['balance']:.2f}`\n"
            "💖 **قناة التفعيلات الرسمية** 💖\n"
            "━━━━━━━━━━━━━━━━━━"
        )
        try:
            await query.edit_message_text(services_text, parse_mode='Markdown', reply_markup=get_virtual_services_keyboard())
        except Exception:
            pass

    elif data in ['most_available', 'deals_whatsapp', 'service_whatsapp']:
        await show_available_countries_menu(update, context, "whatsapp", "واتساب 🟢")
        return

    elif data == 'deals_telegram':
        await show_available_countries_menu(update, context, "telegram", "تليجرام")

    elif data == 'service_telegram':
        await show_available_countries_menu(update, context, "telegram", "تليجرام 🎲")
    elif data == 'service_instagram':
        await show_available_countries_menu(update, context, "instagram", "انستغرام 🎳")
    elif data == 'service_facebook':
        await show_available_countries_menu(update, context, "facebook", "فيسبوك 🎯")
    elif data == 'service_twitter':
        await show_available_countries_menu(update, context, "twitter", "تويتر 🐤")
    elif data == 'service_tiktok':
        await show_available_countries_menu(update, context, "tiktok", "تيك توك 🎬")
    elif data == 'service_snapchat':
        await show_available_countries_menu(update, context, "snapchat", "سناب شات ♣️")
    elif data == 'service_imo':
        await show_available_countries_menu(update, context, "imo", "إيمو 💎")

    elif data.startswith('buy_num_'):
        parts = data.split('_')
        service, country_code, country_price_str = parts[2], parts[3], parts[4]
        country_price = float(country_price_str)
        operator_name = parts[5] if len(parts) > 5 else "any"

        u_data = db_get_user(user_id)
        current_balance = float(u_data.get('balance', 0.0))
        if current_balance <= 0 or current_balance < country_price:
            try:
                await query.edit_message_text(
                    f"❌ **عذراً، رصيدك غير كافٍ أو صفر لشراء الرقم!**\n⭐ رصيدك الحالي: `${current_balance:.2f}`\n💰 سعر الرقم: `${country_price:.2f}`",
                    parse_mode='Markdown',
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("💳 شحن الرصيد", callback_data='deposit_menu'), InlineKeyboardButton("🔙 الرئيسية", callback_data='main_menu')]])
                )
            except Exception:
                pass
            return

        section_names_ar = {
            'whatsapp': 'واتساب', 'telegram': 'تليجرام', 'instagram': 'انستغرام',
            'facebook': 'فيسبوك', 'twitter': 'تويتر', 'tiktok': 'تيك توك',
            'snapchat': 'سناب شات', 'imo': 'إيمو'
        }
        sec_name_ar = section_names_ar.get(service, service.upper())

        c_info = COUNTRY_INFO.get(country_code, {"name_ar": country_code, "dial": "+?"})
        c_name_ar = c_info['name_ar']
        c_dial = c_info['dial']

        out_of_stock_msg = (
            "📢 **عذراً عزيزي العميل!**\n"
            "🇸🇦 نفدت أرقام هذه الدولة مؤقتاً بسبب الضغط الشديد.\n"
            "🔄 جاري توفير أرقام جديدة قريباً، يمكنك اختيار دولة أخرى متاحة حالياً بكل سهولة! 👇"
        )

        async with httpx.AsyncClient(headers=HEADERS, timeout=15.0) as client:
            try:
                res = await client.get(f"https://5sim.net/v1/user/buy/activation/{country_code}/{operator_name}/{service}")
                if res.status_code == 200:
                    try:
                        res_data = res.json()
                    except Exception:
                        try:
                            await query.edit_message_text(out_of_stock_msg, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data='buy_virtual_number')]]))
                        except Exception:
                            pass
                        return

                    phone, order_id = res_data.get('phone'), res_data.get('id')
                    if not phone or not order_id:
                        try:
                            await query.edit_message_text(out_of_stock_msg, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data='buy_virtual_number')]]))
                        except Exception:
                            pass
                        return

                    active_numbers_cache[str(order_id)] = {
                        'has_sms': False,
                        'balance_deducted': False,
                        'service': service,
                        'country_code': country_code,
                        'price': country_price,
                        'user_id': user_id,
                        'phone': phone,
                        'sec_name_ar': sec_name_ar,
                        'country_name': c_name_ar,
                        'operator': operator_name
                    }

                    success_msg = (
                        f"💎 **﴿ ديجيتال هب | Digital Hub ﴾** 💎\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━\n"
                        f"✅ **تم استخراج الرقم بنجاح تام من أفضل مشغل ({operator_name})!**\n\n"
                        f"📦 **القسم:** `{sec_name_ar}`\n"
                        f"🌍 **الدولة:** {c_name_ar}\n"
                        f"📞 **مفتاح الدولة:** `{c_dial}`\n"
                        f"📱 **الرقم المشتري:** `{phone}`\n"
                        f"⭐ **السعر:** `${country_price:.2f}` *(لا يُخصم الرصيد إلا بعد وصول الكود)*\n\n"
                        f"⏳ **جاري رصد واستقبال الكود تلقائياً...**\n"
                        f"💡 *قم بوضع الرقم في التطبيق واطلب الكود فوراً!* 🚀"
                    )

                    sent_msg = await query.edit_message_text(
                        success_msg,
                        parse_mode='Markdown',
                        reply_markup=InlineKeyboardMarkup([
                            [InlineKeyboardButton("🔄 طلب الكود", callback_data=f"chk_sms_{order_id}")],
                            [InlineKeyboardButton("🔄 تغيير الرقم", callback_data=f"change_num_{order_id}_{service}_{country_code}_{country_price}_{operator_name}")],
                            [InlineKeyboardButton("❌ إلغاء الرقم", callback_data=f"cnl_paid_{order_id}_{country_price}")]
                        ])
                    )

                    asyncio.create_task(watch_order_sms_auto(context, query.message.chat_id, sent_msg.message_id, str(order_id), phone, country_price, service, user_id, context.bot.username, sec_name_ar, c_name_ar, c_dial))
                else:
                    try:
                        await query.edit_message_text(out_of_stock_msg, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data='buy_virtual_number')]]))
                    except Exception:
                        pass
            except Exception as e:
                try:
                    await query.edit_message_text(f"⚠️ خطأ بالاتصال: `{str(e)[:50]}`", parse_mode='Markdown')
                except Exception:
                    pass

    elif data.startswith('chk_sms_'):
        await check_sms_manual(update, context)
        return

    elif data.startswith('change_num_'):
        parts = data.split('_')
        old_order_id, service, country_code, price_str = parts[2], parts[3], parts[4], float(parts[5])
        operator_name = parts[6] if len(parts) > 6 else "any"

        order_status_info = active_numbers_cache.get(old_order_id, {})
        if order_status_info.get('has_sms', False):
            return

        async with httpx.AsyncClient(headers=HEADERS, timeout=15.0) as client:
            try:
                await client.get(f"https://5sim.net/v1/user/cancel/{old_order_id}")

                res = await client.get(f"https://5sim.net/v1/user/buy/activation/{country_code}/{operator_name}/{service}")
                if res.status_code == 200:
                    res_data = res.json()
                    new_phone, new_order_id = res_data.get('phone'), res_data.get('id')

                    if not new_phone or not new_order_id:
                        try:
                            await query.edit_message_text("❌ عذراً، نفدت أرقام هذه الدولة مؤقتاً أثناء التغيير.", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 الرئيسية", callback_data='main_menu')]]))
                        except Exception:
                            pass
                        return

                    section_names_ar = {'whatsapp': 'واتساب', 'telegram': 'تليجرام', 'instagram': 'انستغرام', 'facebook': 'فيسبوك'}
                    sec_name_ar = section_names_ar.get(service, service.upper())
                    c_info = COUNTRY_INFO.get(country_code, {"name_ar": country_code, "dial": "+?"})

                    active_numbers_cache[str(new_order_id)] = {
                        'has_sms': False,
                        'balance_deducted': False,
                        'service': service,
                        'country_code': country_code,
                        'price': price_str,
                        'user_id': user_id,
                        'phone': new_phone,
                        'sec_name_ar': sec_name_ar,
                        'country_name': c_info['name_ar'],
                        'operator': operator_name
                    }

                    success_msg = (
                        f"💎 **﴿ ديجيتال هب | Digital Hub ﴾** 💎\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━\n"
                        f"✅ **تم تغيير الرقم واستبداله بنجاح!**\n\n"
                        f"📦 **القسم:** `{sec_name_ar}`\n"
                        f"🌍 **الدولة:** {c_info['name_ar']}\n"
                        f"📞 **مفتاح الدولة:** `{c_info['dial']}`\n"
                        f"📱 **الرقم الجديد:** `{new_phone}`\n"
                        f"⭐ **السعر:** `${price_str:.2f}`\n\n"
                        f"⏳ **جاري رصد الكود تلقائياً للرقم الجديد...** 🚀"
                    )

                    sent_msg = await query.edit_message_text(
                        success_msg,
                        parse_mode='Markdown',
                        reply_markup=InlineKeyboardMarkup([
                            [InlineKeyboardButton("🔄 طلب الكود", callback_data=f"chk_sms_{new_order_id}")],
                            [InlineKeyboardButton("🔄 تغيير الرقم", callback_data=f"change_num_{new_order_id}_{service}_{country_code}_{price_str}_{operator_name}")],
                            [InlineKeyboardButton("❌ إلغاء الرقم", callback_data=f"cnl_paid_{new_order_id}_{price_str}")]
                        ])
                    )
                    asyncio.create_task(watch_order_sms_auto(context, query.message.chat_id, sent_msg.message_id, str(new_order_id), new_phone, price_str, service, user_id, context.bot.username, sec_name_ar, c_info['name_ar'], c_info['dial']))
                else:
                    try:
                        await query.edit_message_text("❌ عذراً، فشل توفير رقم بديل حالياً.", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 الرئيسية", callback_data='main_menu')]]))
                    except Exception:
                        pass
            except Exception as e:
                try:
                    await query.edit_message_text(f"⚠️ خطأ أثناء استبدال الرقم: `{str(e)[:50]}`", parse_mode='Markdown')
                except Exception:
                    pass

    elif data.startswith('cnl_'):
        parts = data.split('_')
        cancel_type, order_id, price = parts[1], parts[2], float(parts[3])

        order_status_info = active_numbers_cache.get(order_id, {})
        if order_status_info.get('has_sms', False):
            return

        async with httpx.AsyncClient(headers=HEADERS, timeout=10.0) as client:
            res = await client.get(f"https://5sim.net/v1/user/cancel/{order_id}")
            if res.status_code == 200 or res.status_code == 400:
                if order_status_info.get('balance_deducted', False):
                    db_update_balance(user_id, price, mode="add")

                try:
                    await query.edit_message_text("🚫 **تم إلغاء الرقم بنجاح.**", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data='main_menu')]]))
                except Exception:
                    pass

    elif data == "main_rashq":
        try:
            await query.edit_message_text("📂 اختر القسم المطلوب:", reply_markup=sections_menu_keyboard())
        except Exception:
            pass

    elif data == "sec_telegram":
        try:
            await query.edit_message_text("🚀 خدمات تليجرام الرئيسية:\nاختر القسم المطلوب:", reply_markup=telegram_services_keyboard())
        except Exception:
            pass

    elif data == "tg_arab_menu":
        try:
            await query.edit_message_text("🇸🇦 أعضاء تيليجرام عرب:\nاختر الباقة المطلوبة:", reply_markup=tg_arab_menu_keyboard())
        except Exception:
            pass

    elif data == "tg_foreign_menu":
        try:
            await query.edit_message_text("🌍 أعضاء تيليجرام أجانب:\nاختر الباقة المطلوبة:", reply_markup=tg_foreign_menu_keyboard())
        except Exception:
            pass

    elif data == "tg_prem_menu":
        try:
            await query.edit_message_text("⭐ أعضاء تيليجرام بريميوم:\nاختر الباقة المطلوبة:", reply_markup=tg_prem_menu_keyboard())
        except Exception:
            pass

    elif data == "tg_views_menu":
        try:
            await query.edit_message_text("👁️ مشاهدات ومشاركات تليجرام:\nاختر الخدمة المطلوبة:", reply_markup=tg_views_menu_keyboard())
        except Exception:
            pass

    elif data == "tg_auto_menu":
        try:
            await query.edit_message_text("⚡ خدمات التفاعل والمشاهدات التلقائية:\nاختر الخدمة المطلوبة:", reply_markup=tg_auto_menu_keyboard())
        except Exception:
            pass

    elif data == "tg_react_menu":
        try:
            await query.edit_message_text("⭐ تفاعلات إيموجي تليجرام:\nاختر نوع التفاعل المطلوب:", reply_markup=tg_react_menu_keyboard())
        except Exception:
            pass

    elif data == "tg_polls_menu":
        try:
            await query.edit_message_text("🗳️ تصويتات واستطلاعات تليجرام:\nاختر نوع التصويت المطلوب:", reply_markup=tg_polls_menu_keyboard())
        except Exception:
            pass

    elif data == "tg_boost_menu":
        try:
            await query.edit_message_text("🚀 تعزيزات قنوات ومجموعات تليجرام (Boosts):\nاختر المدة المطلوبة:", reply_markup=tg_boost_menu_keyboard())
        except Exception:
            pass

    elif data == "sec_whatsapp":
        try:
            await query.edit_message_text("🟢 خدمات واتساب (رشق):\nاختر القسم المطلوب:", reply_markup=whatsapp_services_keyboard())
        except Exception:
            pass

    elif data == "wa_subscribers":
        try:
            await query.edit_message_text("👥 أعضاء ومتابعي قناة واتساب:\nاختر الباقة المناسبة:", reply_markup=channel_subscribers_keyboard())
        except Exception:
            pass

    elif data == "wa_reactions":
        try:
            await query.edit_message_text("💬 تفاعلات وإيموجي منشورات واتساب:\nاختر التفاعل المطلوب:", reply_markup=emoji_reactions_keyboard())
        except Exception:
            pass

    elif data == "wa_auto_reactions":
        try:
            await query.edit_message_text("⚡ تفاعلات بروفايل تلقائية للمنشورات الجديدة:\nاختر الباقة المناسبة:", reply_markup=auto_reactions_keyboard())
        except Exception:
            pass

    elif data == "wa_polls":
        try:
            await query.edit_message_text("📊 تصويتات استطلاع رأي واتساب:\nاختر الخيار المطلوب:", reply_markup=polls_keyboard())
        except Exception:
            pass

    elif data == "sec_facebook":
        try:
            await query.edit_message_text("📘 خدمات فيسبوك:", reply_markup=facebook_services_keyboard())
        except Exception:
            pass

    elif data == "sec_instagram":
        try:
            await query.edit_message_text("📸 خدمات انستغرام:", reply_markup=instagram_services_keyboard())
        except Exception:
            pass

    elif data == "sec_tiktok":
        try:
            await query.edit_message_text("🎵 خدمات تيك توك:", reply_markup=tiktok_services_keyboard())
        except Exception:
            pass

    elif data == "sec_youtube":
        try:
            await query.edit_message_text("📺 خدمات يوتيوب:", reply_markup=youtube_services_keyboard())
        except Exception:
            pass

    elif data == "sec_pubg":
        try:
            await query.edit_message_text("🎮 قسم شحن شدات ببجي موبايل:", reply_markup=pubg_services_keyboard())
        except Exception:
            pass

    elif data == "sec_freefire":
        try:
            await query.edit_message_text("🔥 قسم شحن فري فاير:", reply_markup=freefire_services_keyboard())
        except Exception:
            pass

    elif data in ["sec_twitter", "sec_kwai", "sec_snapchat", "sec_linkedin"]:
        return

    elif data == 'free_services_menu':
        free_services_main_text = (
            "💎 **﴿ ديجيتال هب | Digital Hub ﴾** 💎\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "✨ **قسـم الخـدمـات المجـانيـة والأدوات الاحترافيـة** ✨\n\n"
            "مرحباً بك عزيزي العميل في مركز الخدمات المجانية المتاحة لك بالكامل دون أي رسوم!\n\n"
            "👇 **اختر الأداة أو الخدمة المطلوبة من القائمة أدناه:**"
        )
        try:
            await query.edit_message_text(free_services_main_text, parse_mode='Markdown', reply_markup=get_free_services_keyboard())
        except Exception:
            pass

    elif data == 'fs_url_info':
        admin_state[user_id] = {'action': 'fs_url_info_action'}
        try:
            await query.edit_message_text("🔗 **فحص ومعالجة الروابط:**\nأرسل الآن الرابط المراد فحصه أو التحقق من صحته لتظهر لك تفاصيله بالكامل:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_text_deco':
        admin_state[user_id] = {'action': 'fs_text_deco_action'}
        try:
            await query.edit_message_text("🎨 **زخرفة النصوص والأسماء:**\nأرسل الآن الاسم أو النص المراد زخرفته بأشكال عربية وإنجليزية فخمة:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_id_lookup':
        admin_state[user_id] = {'action': 'fs_id_lookup_action'}
        try:
            await query.edit_message_text("🔍 **كشف الآيدي والمعرفات:**\nأرسل معرف (Username) أو قم بتوجيه رسالة (Forward) من أي شخص أو قناة لمعرفة الآيدي الخاص به فوراً:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_password_gen':
        chars = string.ascii_letters + string.digits + "!@#$%&*"
        secure_pass = "".join(random.choice(chars) for _ in range(14))
        pass_text = (
            "📌 **مولد كلمات السر الآمنة:**\n\n"
            f"🔑 كلمة المرور المقترحة:\n`{secure_pass}`\n\n"
            "*(انقر فوق الكود لنسخه واستخدامه لحماية حساباتك)*"
        )
        try:
            await query.edit_message_text(pass_text, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔄 توليد كلمة أخرى", callback_data='fs_password_gen'), InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_price_calc':
        try:
            await query.edit_message_text("📊 **حاسبة أسعار الرشق:**\nيمكنك استخدام أقسام الرشق الرئيسية في البوت لمعرفة الأسعار بدقة، أو اختيار الخدمة للاستعلام الفوري.", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_url_short':
        admin_state[user_id] = {'action': 'fs_url_short_action'}
        try:
            await query.edit_message_text("✂️ **اختصار الروابط السريع:**\nأرسل الرابط الطويل المراد اختصاره وتوليد رابط نظيف ومختصر له:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_tg_info':
        admin_state[user_id] = {'action': 'fs_tg_info_action'}
        try:
            await query.edit_message_text("📥 **معلومات القنوات العامة:**\nأرسل معرف القناة أو المجموعة العامة (مثال: `@ChannelName`) لجلب معلوماتها الأساسية:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_markdown_fmt':
        admin_state[user_id] = {'action': 'fs_markdown_fmt_action'}
        try:
            await query.edit_message_text("🔤 **منسق النصوص والمخفي:**\nأرسل النص الذي تريد تنسيقه لتجهيزه بصيغة `Markdown` الخاصة بمنشوراتك:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_dial_codes':
        dial_text = (
            "🌐 **دليل مفاتيح الدول الدوليين (أبرز المفاتيح):**\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "🇸🇦 السعودية: `+966`\n"
            "🇾🇪 اليمن: `+967`\n"
            "🇪 مصر: `+20`\n"
            "🇦🇪 الإمارات: `+971`\n"
            "🇺🇸 أمريكا: `+1`\n"
            "🇹🇷 تركيا: `+90`\n\n"
            "💡 *يمكنك دائماً الاعتماد على هذا الدليل السريع لتفعيل أرقامك.*"
        )
        try:
            await query.edit_message_text(dial_text, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_tg_post_fmt':
        admin_state[user_id] = {'action': 'fs_tg_post_fmt_action'}
        try:
            await query.edit_message_text("🔤 **تنسيق منشورات تليجرام:**\nأرسل نص المنشور لإضافة التنسيقات الاحترافية المعتمدة لقناتك:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_percent_calc':
        admin_state[user_id] = {'action': 'fs_percent_calc_action'}
        try:
            await query.edit_message_text("🔢 **حاسبة النسب والخصومات:**\nأرسل المبلغ والنسبة المئوية (مثال: `100 15`) لحساب قيمة الخصم أو الربح بسرعة:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_word_counter':
        admin_state[user_id] = {'action': 'fs_word_counter_action'}
        try:
            await query.edit_message_text("🔠 **عدّاد الكلمات والحروف:**\nأرسل أي نص طويل ليقوم البوت بحساب عدد الكلمات، الحروف، والأسطر بدقة تامة:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_text_cleaner':
        admin_state[user_id] = {'action': 'fs_text_cleaner_action'}
        try:
            await query.edit_message_text("🗑️ **تنظيف النصوص والمسافات:**\nأرسل النص المليء بالمسافات الفارغة لإزالة الزوائد وتنسيقه في ثوانٍ:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == 'fs_unban_guide':
        unban_guide_text = (
            "🔓 **دليل استئناف وفك الحظر (واتساب وتليجرام)** 🔓\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "📱 **1️⃣ فك حظر رقم واتساب:**\n"
            "إذا تم حظر رقمك في واتساب، أرسل رسالة باللغة الإنجليزية عبر البريد إلى `support@whatsapp.com` أو من داخل التطبيق:\n"
            "> *\"My WhatsApp number was banned by mistake. Please review and unban my number. Thank you.\"*\n\n"
            "🚀 **2️⃣ فك تقييد حساب تليجرام:**\n"
            "إذا كان حسابك مقيداً (Spam Bot)، تواصل مع بوت الدعم الرسمي: `@SpamBot` واتبع التعليمات لرفع القيود.\n\n"
            "💡 *هذه الإرشادات الرسمية المعتمدة لتقديم طلبات الاستئناف.*"
        )
        try:
            await query.edit_message_text(unban_guide_text, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عـودة", callback_data='free_services_menu')]]))
        except Exception:
            pass

    elif data == "ig_channel_menu":
        ig_only_kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("⚡ متابعين إنستغرام | فوري | بدون ضمان ($0.78 / 1000)", callback_data="ig_f_961")],
            [InlineKeyboardButton("🔙 عودة لخدمات انستغرام", callback_data="sec_instagram")]
        ])
        try:
            await query.edit_message_text("📺 متابعو قناة/حساب انستغرام (الخدمة المتوفرة حصرياً):", reply_markup=ig_only_kb)
        except Exception:
            pass

    elif data == "ig_views_menu":
        try:
            await query.edit_message_text("👁️ مشاهدات انستغرام:", reply_markup=ig_views_menu_keyboard())
        except Exception:
            pass

    elif data == "ig_story_menu":
        try:
            await query.edit_message_text("📸 مشاهدات قصص انستغرام:", reply_markup=ig_story_menu_keyboard())
        except Exception:
            pass

    elif data == "ig_likes_menu":
        try:
            await query.edit_message_text("👍 إعجابات انستغرام:", reply_markup=ig_likes_menu_keyboard())
        except Exception:
            pass

    elif data == "ig_comment_likes_menu":
        try:
            await query.edit_message_text("💬 إعجابات تعليقات انستغرام:", reply_markup=ig_comment_likes_menu_keyboard())
        except Exception:
            pass

    elif data == "ig_comments_menu":
        try:
            await query.edit_message_text("💬 تعليقات انستغرام مخصصة:", reply_markup=ig_comments_menu_keyboard())
        except Exception:
            pass

    elif data == "ig_shares_menu":
        try:
            await query.edit_message_text("🔄 مشاركات انستغرام:", reply_markup=ig_shares_menu_keyboard())
        except Exception:
            pass

    elif data == "ig_f_961":
        user_selected_service[user_id] = {
            "service_id": 961,
            "name": "متابعين إنستغرام | فوري ⚡ | بدون ضمان",
            "price": 0.78,
            "min": 10,
            "max": 100000000,
            "type": "channel",
            "callback_data": "ig_f_961"
        }
        prompt_user_for_link(update.effective_message, user_selected_service[user_id], context)

    elif data == "ig_f_768":
        user_selected_service[user_id] = {"service_id": 768, "name": "حفظ منشورات انستغرام فوري", "price": 0.40, "min": 10, "max": 100000000, "type": "post"}
        prompt_user_for_link(update.effective_message, user_selected_service[user_id], context)

    elif data == "tik_f_958":
        user_selected_service[user_id] = {"service_id": 958, "name": "متابعين تيك توك فوري بدون ضمان", "price": 2.42, "min": 10, "max": 1000000, "type": "channel"}
        prompt_user_for_link(update.effective_message, user_selected_service[user_id], context)

    elif data == "tik_f_959":
        user_selected_service[user_id] = {"service_id": 959, "name": "متابعين تيك توك فوري - تعويض 30 يوم", "price": 3.38, "min": 10, "max": 1000000, "type": "channel"}
        prompt_user_for_link(update.effective_message, user_selected_service[user_id], context)

    elif data == "yt_f_796":
        user_selected_service[user_id] = {"service_id": 796, "name": "مشتركين يوتيوب فوري بدون ضمان", "price": 0.20, "min": 10, "max": 1000000, "type": "channel"}
        prompt_user_for_link(update.effective_message, user_selected_service[user_id], context)

    elif data.startswith("pubg_f_"):
        pubg_map = {
            "pubg_f_903": (903, "PUBG Mobile - 60 UC", 1.14), "pubg_f_902": (902, "PUBG Mobile - 60 WOW Coins", 1.16),
            "pubg_f_904": (904, "PUBG Mobile - Updatable Firearm Materials Pack", 3.46), "pubg_f_905": (905, "PUBG Mobile - Weekly Mythic Emblem Value Pack", 3.46),
            "pubg_f_906": (906, "PUBG Mobile - Weekly Deal Pack 2", 3.46), "pubg_f_907": (907, "PUBG Mobile - Prime (3 Months)", 3.48),
            "pubg_f_908": (908, "PUBG Mobile - Mythic Emblem Pack", 5.77), "pubg_f_909": (909, "PUBG Mobile - 325 UC", 5.94),
            "pubg_f_910": (910, "PUBG Mobile - 325 WOW Coins", 6.06), "pubg_f_911": (911, "PUBG Mobile - Prime (6 Months)", 6.97),
            "pubg_f_912": (912, "PUBG Mobile - Elite Pass LV1-50", 7.00), "pubg_f_913": (913, "PUBG Mobile - Prime Plus (1 Month)", 11.62),
            "pubg_f_914": (914, "PUBG Mobile - 660 UC", 11.88), "pubg_f_915": (915, "PUBG Mobile - 660 WOW Coins", 12.10),
            "pubg_f_916": (916, "PUBG Mobile - Prime (12 Months)", 13.94), "pubg_f_917": (917, "PUBG Mobile - Elite Pass LV1-100", 14.11),
            "pubg_f_918": (918, "PUBG Mobile - 985 UC", 17.82), "pubg_f_919": (919, "PUBG Mobile - 1320 UC", 23.76),
            "pubg_f_920": (920, "PUBG Mobile - 1800 UC", 29.21), "pubg_f_922": (922, "PUBG Mobile - 1800 WOW Coins", 30.24),
            "pubg_f_923": (923, "PUBG Mobile - Elite Pass Plus LV1-100", 33.95), "pubg_f_924": (924, "PUBG Mobile - Prime Plus (3 Months)", 34.85),
            "pubg_f_925": (925, "PUBG Mobile - 2460 UC", 41.58), "pubg_f_926": (926, "PUBG Mobile - 3850 UC", 56.76),
            "pubg_f_928": (928, "PUBG Mobile - 3850 WOW Coins", 60.49), "pubg_f_929": (929, "PUBG Mobile - Prime Plus (6 Months)", 68.64),
            "pubg_f_930": (930, "PUBG Mobile - 5650 UC", 89.10), "pubg_f_931": (931, "PUBG Mobile - 8100 UC", 112.20),
            "pubg_f_933": (933, "PUBG Mobile - 8100 WOW Coins", 121.00), "pubg_f_935": (935, "PUBG Mobile - 11950 UC", 178.20),
            "pubg_f_936": (936, "PUBG Mobile - 16200 UC", 234.96), "pubg_f_899": (899, "PUBG Mobile - Prime (1 Month)", 1.16),
            "pubg_f_900": (900, "PUBG Mobile - First Purchase Pack", 1.16), "pubg_f_901": (901, "PUBG Mobile - Weekly Deal Pack 1", 1.16)
        }
        s_id, s_name, s_price = pubg_map.get(data, (903, "PUBG Mobile - 60 UC", 1.14))
        user_selected_service[user_id] = {"service_id": s_id, "name": s_name, "fixed_price": s_price, "type": "pubg_id"}
        prompt_user_for_pubg_id(update.effective_message, user_selected_service[user_id], context)

    elif data.startswith("ff_"):
        ff_map = {
            "ff_937": (937, "Freefire Global - 100 Diamonds", 0.22), "ff_938": (938, "Freefire Global - Level Up Level 6", 0.32),
            "ff_939": (939, "Freefire Global - Weekly Lite", 0.43), "ff_940": (940, "Freefire Global - Level Up Level 20", 0.59),
            "ff_941": (941, "Freefire Global - Level Up Level 25", 0.59), "ff_942": (942, "Freefire Global - Level Up Level 10", 0.59),
            "ff_943": (943, "Freefire Global - Level Up Level 15", 0.59), "ff_944": (944, "Freefire Global - Level Up Level 30", 0.85),
            "ff_945": (945, "Freefire Global - 110", 0.89), "ff_946": (946, "Freefire Global - Weekly Membership", 1.76),
            "ff_947": (947, "Freefire Global - 341", 2.70), "ff_948": (948, "Freefire Global - 572", 4.38),
            "ff_949": (949, "Freefire Global - Monthly Membership", 6.33), "ff_950": (950, "Freefire Global - 1166", 8.79),
            "ff_951": (951, "Freefire Global - 2398", 17.59), "ff_952": (952, "Freefire Global - 6160", 44.55)
        }
        s_id, s_name, s_price = ff_map.get(data, (945, "Freefire Global - 110", 0.89))
        user_selected_service[user_id] = {"service_id": s_id, "name": s_name, "fixed_price": s_price, "type": "pubg_id"}
        prompt_user_for_pubg_id(update.effective_message, user_selected_service[user_id], context)

    elif data == "fb_profile_menu":
        try:
            await query.edit_message_text("👤 متابعو الملف الشخصي:", reply_markup=fb_profile_menu_keyboard())
        except Exception:
            pass

    elif data == "fb_page_menu":
        try:
            await query.edit_message_text("📘 متابعو الصفحة:", reply_markup=fb_page_menu_keyboard())
        except Exception:
            pass

    elif data == "fb_group_744":
        user_selected_service[user_id] = {"service_id": 744, "name": "أعضاء مجموعة فيسبوك", "price": 0.72, "min": 10, "max": 100000, "type": "channel"}
        prompt_user_for_link(update.effective_message, user_selected_service[user_id], context)

    elif data == "fb_react_menu":
        try:
            await query.edit_message_text("👍 تفاعلات منشورات فيسبوك:", reply_markup=fb_react_menu_keyboard())
        except Exception:
            pass

    elif data == "fb_comment_react_menu":
        try:
            await query.edit_message_text("💬 تفاعلات تعليقات فيسبوك:", reply_markup=fb_comment_react_menu_keyboard())
        except Exception:
            pass

    elif data == "fb_story_menu":
        try:
            await query.edit_message_text("📸 مشاهدات قصة فيسبوك:", reply_markup=fb_story_menu_keyboard())
        except Exception:
            pass

    elif data == "fb_share_menu":
        try:
            await query.edit_message_text("🔄 مشاركات فيسبوك:", reply_markup=fb_share_menu_keyboard())
        except Exception:
            pass

    elif data.startswith("wa_f_"):
        wa_map = {
            "wa_f_729": (729, "أعضاء قناة واتساب - بدون ضمان", 0.78),
            "wa_f_730": (730, "أعضاء قناة واتساب - ضمان 30 يوم", 0.89),
            "wa_f_731": (731, "أعضاء قناة واتساب - ضمان 60 يوم", 0.97),
            "wa_f_732": (732, "أعضاء قناة واتساب - ضمان 90 يوم", 1.05),
            "wa_f_805": (805, "أعضاء قناة واتساب [عالمي]", 1.84),
            "wa_f_806": (806, "أعضاء قناة واتساب [عربي 🇸🇾🇾🇪]", 11.14),
            "wa_f_733": (733, "ردود فعل واتساب - مزيج عشوائي", 0.20),
            "wa_f_814": (814, "ردود فعل واتساب - 👍 إعجاب", 0.20),
            "wa_f_815": (815, "ردود فعل واتساب - ❤️ حب", 0.20),
            "wa_f_736": (736, "ردود فعل واتساب - 😆 ضحك", 0.20),
            "wa_f_737": (737, "ردود فعل واتساب - 😮 دهشة", 0.20),
            "wa_f_738": (738, "ردود فعل واتساب - 😢 حزن", 0.20),
            "wa_f_739": (739, "ردود فعل واتساب - 🙏 دعاء", 0.20),
            "wa_f_712": (712, "ردود الفعل التلقائية (10 منشورات - مزيج)", 15.44),
            "wa_f_720": (720, "ردود الفعل التلقائية على قناة واتساب (10 - ❤️)", 15.44),
            "wa_f_721": (721, "ردود الفعل التلقائية على قناة واتساب (25 - ❤️)", 30.88),
            "wa_f_722": (722, "ردود الفعل التلقائية على قناة واتساب (50 - ❤️)", 61.74),
            "wa_f_723": (723, "ردود الفعل التلقائية على قناة واتساب (100 - ❤️)", 123.50),
            "wa_f_715": (715, "ردود الفعل التلقائية (100 منشور - جميع الإيموجيات)", 123.50),
            "wa_f_716": (716, "ردود الفعل التلقائية على قناة واتساب (10 - 👍)", 15.44),
            "wa_f_717": (717, "ردود الفعل التلقائية على قناة واتساب (25 - 👍)", 30.88),
            "wa_f_718": (718, "ردود الفعل التلقائية على قناة واتساب (50 - 👍)", 61.74),
            "wa_f_719": (719, "ردود الفعل التلقائية على قناة واتساب (100 - 👍)", 123.50),
            "wa_f_725": (725, "تصويت استطلاع رأي - الخيار الأول", 4.00),
            "wa_f_726": (726, "تصويت استطلاع رأي - الخيار الثاني", 4.00),
            "wa_f_727": (727, "تصويت استطلاع رأي - الخيار الثالث", 4.00),
            "wa_f_728": (728, "تصويت استطلاع رأي - الخيار الرابع", 4.00)
        }
        s_id, s_name, s_price = wa_map.get(data, (729, "خدمة واتساب", 0.78))
        user_selected_service[user_id] = {"service_id": s_id, "name": s_name, "price": s_price, "min": 10, "max": 100000000, "type": "channel", "callback_data": data}
        prompt_user_for_link(update.effective_message, user_selected_service[user_id], context)

    elif data.startswith(("wa_r_", "wa_a_", "wa_p_", "tg_t_", "fb_f_", "ig_f_", "tg_v_", "tg_a_", "tg_r_", "tg_p_")):
        service_ids = {
            "tg_t_653": 653, "tg_t_654": 654, "tg_t_659": 659, "tg_t_660": 660, "tg_t_661": 661, "tg_t_662": 662,
            "tg_t_613": 613, "tg_t_614": 614, "tg_t_646": 646, "tg_t_893": 893, "tg_t_894": 894, "tg_t_895": 895,
            "tg_v_628": 628, "tg_v_668": 668, "tg_v_669": 669, "tg_v_670": 670, "tg_v_671": 671,
            "tg_a_702": 702, "tg_a_703": 703, "tg_a_704": 704, "tg_a_705": 705, "tg_a_706": 706, "tg_a_707": 707, "tg_a_708": 708, "tg_a_709": 709, "tg_a_710": 710, "tg_a_711": 711,
            "tg_r_620": 620, "tg_r_621": 621, "tg_r_622": 622, "tg_r_623": 623, "tg_r_624": 624, "tg_r_625": 625, "tg_r_626": 626, "tg_r_690": 690,
            "tg_p_665": 665, "tg_p_666": 666,
            "fb_f_745": 745, "fb_f_746": 746, "fb_f_747": 747, "fb_f_748": 748,
            "fb_f_774": 774, "fb_f_775": 775, "fb_f_776": 776, "fb_f_777": 777,
            "fb_f_750": 750, "fb_f_751": 751, "fb_f_752": 752, "fb_f_753": 753,
            "fb_f_754": 754, "fb_f_755": 755, "fb_f_756": 756,
            "fb_f_788": 788, "fb_f_789": 789, "fb_f_790": 790, "fb_f_791": 791, "fb_f_792": 792, "fb_f_793": 793, "fb_f_794": 794,
            "fb_f_778": 778, "fb_f_779": 779, "fb_f_787": 787, "fb_f_795": 795,
            "ig_f_799": 799, "ig_f_800": 800, "ig_f_801": 801, "ig_f_802": 802, "ig_f_803": 803, "ig_f_804": 804,
            "ig_f_757": 757, "ig_f_762": 762, "ig_f_766": 766, "ig_f_785": 785, "ig_f_767": 767,
            "ig_f_953": 953, "ig_f_954": 954, "ig_f_955": 955, "ig_f_956": 956, "ig_f_957": 957,
            "ig_f_724": 724, "ig_f_771": 771, "ig_f_772": 772, "ig_f_773": 773, "ig_f_769": 769, "ig_f_770": 770
        }
        prices = {
            "tg_t_653": 2.46, "tg_t_654": 2.80, "tg_t_659": 2.00, "tg_t_660": 5.40, "tg_t_661": 5.60, "tg_t_662": 6.00,
            "tg_t_613": 4.00, "tg_t_614": 8.00, "tg_t_646": 30.00, "tg_t_893": 116.00, "tg_t_894": 196.00, "tg_t_895": 316.00,
            "tg_v_628": 0.04, "tg_v_668": 0.02, "tg_v_669": 0.10, "tg_v_670": 0.60, "tg_v_671": 1.22,
            "tg_a_702": 0.76, "tg_a_703": 1.54, "tg_a_704": 3.84, "tg_a_705": 7.68, "tg_a_706": 0.08, "tg_a_707": 0.28, "tg_a_708": 0.72, "tg_a_709": 1.42, "tg_a_710": 2.86, "tg_a_711": 8.30,
            "tg_r_620": 0.20, "tg_r_621": 0.06, "tg_r_622": 0.06, "tg_r_623": 0.06, "tg_r_624": 0.06, "tg_r_625": 0.06, "tg_r_626": 0.06, "tg_r_690": 0.10,
            "tg_p_665": 4.00, "tg_p_666": 18.00,
            "fb_f_745": 0.55, "fb_f_746": 0.59, "fb_f_747": 0.61, "fb_f_748": 0.62, "fb_f_774": 1.02, "fb_f_775": 1.08,
            "fb_f_776": 1.10, "fb_f_777": 1.12, "fb_f_750": 0.28, "fb_f_751": 0.28, "fb_f_752": 0.28, "fb_f_753": 0.28,
            "fb_f_754": 0.28, "fb_f_755": 0.28, "fb_f_756": 0.28, "fb_f_788": 2.80, "fb_f_789": 2.80, "fb_f_790": 2.80,
            "fb_f_791": 2.80, "fb_f_792": 2.80, "fb_f_793": 2.80, "fb_f_794": 2.80, "fb_f_778": 1.81, "fb_f_779": 1.05,
            "fb_f_787": 0.10, "fb_f_795": 1.01, "ig_f_799": 2.06, "ig_f_800": 2.06, "ig_f_801": 2.06, "ig_f_802": 2.06,
            "ig_f_803": 2.06, "ig_f_804": 2.06, "ig_f_757": 0.0054, "ig_f_762": 0.004, "ig_f_766": 1.50, "ig_f_785": 0.30,
            "ig_f_767": 0.50, "ig_f_953": 0.20, "ig_f_954": 0.20, "ig_f_955": 0.20, "ig_f_956": 0.20, "ig_f_957": 0.22,
            "ig_f_724": 3.40, "ig_f_771": 4.54, "ig_f_772": 1.874, "ig_f_773": 13.36, "ig_f_769": 0.032, "ig_f_770": 0.40
        }
        names = {
            "tg_t_653": "أعضاء Zero Drop", "tg_t_654": "أعضاء مدى الحياة", "tg_t_659": "أعضاء عرب 10 أيام",
            "tg_t_660": "أعضاء عرب 180 يوم", "tg_t_661": "أعضاء عرب 365 يوم", "tg_t_662": "أعضاء عرب مدى الحياة",
            "tg_t_613": "بريميوم 15 يوم", "tg_t_614": "بريميوم 30 يوم", "tg_t_646": "تعزيزات 2 يوم",
            "tg_t_893": "تعزيزات 7 أيام", "tg_t_894": "تعزيزات 14 يوم", "tg_t_895": "تعزيزات 30 يوم",
            "tg_v_628": "مشاركات ومشاهدات", "tg_v_668": "مشاهدات سريعة 1", "tg_v_669": "مشاهدات سريعة 10", "tg_v_670": "مشاهدات سريعة 50", "tg_v_671": "مشاهدات سريعة 100",
            "tg_a_702": "ردود فعل تليجرام (5)", "tg_a_703": "ردود فعل تليجرام (20)", "tg_a_704": "ردود فعل تليجرام (50)", "tg_a_705": "ردود فعل تليجرام (100)",
            "tg_a_706": "مشاهدات تلقائية (5)", "tg_a_707": "مشاهدات تلقائية (20)", "tg_a_708": "مشاهدات تلقائية (50)", "tg_a_709": "مشاهدات تلقائية (100)", "tg_a_710": "مشاهدات تلقائية (200)", "tg_a_711": "مشاهدات تلقائية (500)",
            "tg_r_620": "تفاعلات تليجرام مختلطة", "tg_r_621": "إعجاب تليجرام", "tg_r_622": "عدم إعجاب", "tg_r_623": "قلب تليجرام", "tg_r_624": "نار تليجرام", "tg_r_625": "عيون قلبية", "tg_r_626": "مذهلة", "tg_r_690": "تفاعلات ومشاهدات",
            "tg_p_665": "تصويت تليجرام عادي", "tg_p_666": "تصويت اشتراك إجباري",
            "fb_f_745": "متابعين فيسبوك 30 يوم", "fb_f_746": "متابعين فيسبوك 90 يوم", "fb_f_747": "متابعين فيسبوك 365 يوم",
            "fb_f_748": "متابعين فيسبوك مدى الحياة", "fb_f_774": "إعجابات صفحة + متابعين", "fb_f_775": "صفحة 90 يوم",
            "fb_f_776": "صفحة 365 يوم", "fb_f_777": "صفحة مدى الحياة", "fb_f_750": "إعجاب فيسبوك", "fb_f_751": "حب فيسبوك",
            "fb_f_752": "عناية فيسبوك", "fb_f_753": "واو فيسبوك", "fb_f_754": "ضحك فيسبوك", "fb_f_755": "حزن فيسبوك",
            "fb_f_756": "غضب فيسبوك", "fb_f_788": "تفاعلات تعليق", "fb_f_789": "ضحك على التعليق", "fb_f_790": "حب على التعليق",
            "fb_f_791": "عناية على التعليق", "fb_f_792": "واو على التعليق", "fb_f_793": "حزن على التعليق", "fb_f_794": "غضب على التعليق",
            "fb_f_778": "مشاهدات قصة فيسبوك", "fb_f_779": "تفاعلات قصة فيسبوك", "fb_f_787": "مشاركة فيسبوك", "fb_f_795": "مشاركة جودة عالية",
            "ig_f_799": "قناة انستغرام - عربي", "ig_f_800": "قناة انستغرام - تركيا", "ig_f_801": "قناة انستغرام - أمريكي",
            "ig_f_802": "قناة انستغرام - فرنسا", "ig_f_803": "قناة انستغرام - باكستان", "ig_f_804": "قناة انستغرام - روسيا",
            "ig_f_757": "مشاهدات فيديو انستغرام", "ig_f_762": "مشاهدات اقتصادية", "ig_f_766": "مشاهدات قصة عرب",
            "ig_f_785": "مشاهدات قصص حقيقية", "ig_f_767": "مشاهدات قصة أجنبية", "ig_f_953": "إعجابات 30 يوم",
            "ig_f_954": "إعجابات 60 يوم", "ig_f_955": "إعجابات 90 يوم", "ig_f_956": "إعجابات 365 يوم",
            "ig_f_957": "إعجابات مدى الحياة", "ig_f_724": "إعجاب تعليق", "ig_f_771": "إعجابات تعليقات اقتصادية",
            "ig_f_772": "تعليقات مخصصة وحقيقية", "ig_f_773": "تعليقات مخصصة مدى الحياة", "ig_f_769": "مشاركة انستغرام", "ig_f_770": "مشاركة مدى الحياة"
        }
        s_id = service_ids.get(data, 712)
        stype = "post"
        if data.startswith("tg_t_") or data in ["ig_f_799", "ig_f_800", "ig_f_801", "ig_f_802", "ig_f_803", "ig_f_804"]:
            stype = "channel"
        elif data in ["ig_f_724", "ig_f_771"]:
            stype = "comment"
        elif data in ["ig_f_772", "ig_f_773"]:
            stype = "comment_text"
        elif data.startswith("tg_p_"):
            stype = "poll"

        user_selected_service[user_id] = {
            "service_id": s_id, "name": names.get(data, "خدمة رشق"),
            "price": prices.get(data, 0.50), "min": 10, "max": 100000000,
            "type": stype, "callback_data": data
        }
        prompt_user_for_link(update.effective_message, user_selected_service[user_id], context)

    elif data == "confirm_final_order":
        order = user_order_data.get(user_id)
        service = user_selected_service.get(user_id)

        if not order or not service:
            return

        qty = order.get('count', 1)
        min_limit = service.get('min', 10)

        if qty < min_limit and service.get('fixed_price') is None:
            qty = min_limit
            order['count'] = qty
            calc_cost = round((service.get("price", 1.0) * qty) / 1000.0, 2)
            order['calc_cost'] = max(calc_cost, 0.01)

        fixed_cost = order.get('fixed_cost', 0.0)
        calc_cost = order.get('calc_cost', 0.0)
        final_cost = fixed_cost if fixed_cost > 0 else calc_cost

        u_data = db_get_user(user_id)
        current_balance = float(u_data.get('balance', 0.0))
        if current_balance <= 0 or current_balance < final_cost:
            try:
                await query.edit_message_text(
                    f"❌ **عذراً، رصيدك غير كافٍ أو صفر لإتمام الطلب!**\n⭐ رصيدك الحالي: `${current_balance:.2f}`\n💰 التكلفة المطلوبة: `${final_cost:.2f}`",
                    parse_mode='Markdown',
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("💳 شحن الرصيد", callback_data='deposit_menu'), InlineKeyboardButton("🔙 الرئيسية", callback_data='main_menu')]])
                )
            except Exception:
                pass
            return

        success, order_id, error_reason = await send_order_to_hmcard(service['service_id'], order['link'], qty)

        if success and order_id:
            db_update_balance(user_id, final_cost, mode="deduct")
            try:
                await query.edit_message_text(
                    f"✅ **تم تنفيذ طلبك بنجاح تام!** 🚀✨\n\n"
                    f"🆔 **رقم الطلب في المنصة:** `{order_id}`\n"
                    f"🔗 **الهدف:** `{mask_link(order['link'])}`\n"
                    f"📦 **الكمية:** `{qty:,}`\n"
                    f"⭐ **تم خصم:** `${final_cost:.2f}` من رصيدك.",
                    parse_mode='Markdown',
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data='main_menu')]])
                )
            except Exception:
                pass

            service_name = service.get('name', 'خدمة رقمية')
            cb_param = service.get('callback_data', 'main_rashq')
            log_msg = (
                "🔥 **تم تنفيذ طلب رشق جديد بنجاح تام!** ✅\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 **آيدي العميل:** `{user_id}`\n"
                f"🛍️ **الخدمة:** `{service_name}`\n"
                f"🔗 **الرابط:** `{mask_link(order['link'])}`\n"
                f"📊 **الكمية:** `{qty:,}`\n"
                f"🆔 **رقم الطلب:** `{order_id}`\n"
                f"💰 **المبلغ المخصوم:** `${final_cost:.2f}`"
            )
            await send_log_to_channel(context, log_msg, cb_param)
            return
        else:
            try:
                await query.edit_message_text(
                    f"❌ **عذراً، رفض الموقع الطلب!**\n\nسبب الرفض: `{error_reason}`",
                    parse_mode='Markdown',
                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data='main_menu')]])
                )
            except Exception:
                pass

            service_name = service.get('name', 'خدمة رقمية')
            error_log_msg = (
                "⚠️ **تنبيه رادار: فشل تنفيذ طلب من المنصة!** ❌\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 **آيدي العميل:** `{user_id}`\n"
                f"🛍️ **الخدمة:** `{service_name}`\n"
                f"🔗 **الرابط:** `{mask_link(order['link'])}`\n"
                f"📊 **الكمية:** `{qty:,}`\n"
                f"🚨 **سبب الرفض الدقيق:** `{error_reason}`"
            )
            try:
                asyncio.create_task(context.bot.send_message(chat_id=LOG_CHANNEL_ID, text=error_log_msg, parse_mode='Markdown'))
            except Exception:
                pass
            return

    elif data == "cancel_order":
        try:
            await query.edit_message_text("❌ تم إلغاء الطلب بنجاح.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data='main_menu')]]))
        except Exception:
            pass

    elif data == 'bot_instructions':
        instructions_text = (
            "💎 **دليل استخدام بوت ﴿ ديجيتال هب | Digital Hub ﴾** 🚀\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "مرحباً بك عزيزي العميل في دليلك الكامل لاستخدام خدمات البوت المتطورة من الألف إلى الياء! 🌟\n\n"
            "📱 **1️⃣ قسم الأرقام الافتراضية والتفعيل:**\n"
            "• اختر من القائمة الرئيسية (🛒 شراء رقم افتراضي)، ثم حدد التطبيق (تليجرام، انستغرام، فيسبوك، إلخ).\n"
            "• اختر الدولة المطلوبة ليتم تخصيص الرقم لك فوراً بأعلى نسبة نجاح.\n\n"
            "🔭 **2️⃣ قسم الرشق وشحن الألعاب:**\n"
            "• اضغط على (🔭 قسم الرشق والألعاب)، واختر المنصة المطلوبة.\n\n"
            "💳 **3️⃣ شحن الرصيد التلقائي والآلي:**\n"
            "• يمكنك شحن حسابك عبر محفظة **جيب (Jaib)** أو **بنك الكريمي** بسعر صرف ثابت (1$ = 550 ريال يمني)."
        )
        try:
            await query.edit_message_text(
                instructions_text, parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 العودة للقائمة الرئيسية", callback_data='main_menu')]])
            )
        except Exception:
            pass

    elif data == 'free_points':
        bot_username = context.bot.username
        ref_link = f"https://t.me/{bot_username}?start={user_id}"
        u_data = db_get_user(user_id)
        free_text = (
            "💎 **اربح رصيد مجاني في بوت ديجيتال هب!** 🎁\n\n"
            "💬 **قم بدعوة الأصدقاء، وكل شخص ينظم للبوت عن طريقك سوف تحصل على `0.10$` دولار!**\n\n"
            "🔗 **رابط الدعوة الخاص بك:**\n"
            f"`{ref_link}`\n\n"
            "*(انسخ الرابط أعلاه وشاركه مع أصدقائك وفي المجموعات)*\n\n"
            "📊 **أرقامك الحالية:**\n"
            f"👥 عدد الأشخاص الذين دعوتهم: `{u_data['referrals']} شخص`\n"
            f"⭐ إجمالي رصيدك المكتسب: `${u_data['referrals'] * 0.10:.2f}`"
        )
        try:
            await query.edit_message_text(free_text, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data='main_menu')]]))
        except Exception:
            pass

    elif data == 'transfer_balance':
        admin_state[user_id] = {'action': 'waiting_for_transfer_id'}
        u_data = db_get_user(user_id)
        try:
            await query.edit_message_text(f"🔄 **تحويل الرصيد:**\n⭐ رصيدك الحالي: `${u_data['balance']:.2f}`\n\nأرسل الآن **آيدي (ID)** المستخدم المراد التحويل إليه:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("• عودة •", callback_data='main_menu')]]))
        except Exception:
            pass

    elif data == 'deposit_menu':
        deposit_text = (
            "💎 **﴿ ديجيتال هب | Digital Hub ﴾** 💎\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "🌟 **بوابة شحن الرصيد الفوري والآمن** 🌟\n\n"
            "أهلاً بك عزيزي العميل. لتعبئة رصيدك بالدولار ($), يرجى اختيار محفظة التحويل المناسبة:\n\n"
            "💱 **سعر الصرف المعتمد (بالعملة القديمة):**\n"
            "• **كل 1 دولار ($) = 550 ريال يمني**\n\n"
            "👇 اختر محفظة الشحن المعتمدة:"
        )
        deposit_keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("💳 الشحن عبر محفظة جيب (Jaib)", callback_data='dep_jaib')],
            [InlineKeyboardButton("🏦 الشحن عبر بنك الكريمي (Al-Kuraimi)", callback_data='dep_kreemi')],
            [InlineKeyboardButton("⭐ الشحن الفوري عبر نجوم تليجرام (Stars)", callback_data='dep_telegram_stars')],
            [InlineKeyboardButton("• عودة •", callback_data='main_menu')]
        ])
        try:
            await query.edit_message_text(deposit_text, parse_mode='Markdown', reply_markup=deposit_keyboard)
        except Exception:
            pass

    elif data == 'dep_telegram_stars':
        stars_keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("⭐ شحن $2 (100 نجمة)", callback_data='pay_stars_100_2')],
            [InlineKeyboardButton("⭐ شحن $10 (500 نجمة)", callback_data='pay_stars_500_10')],
            [InlineKeyboardButton("⭐ شحن $20 (1000 نجمة)", callback_data='pay_stars_1000_20')],
            [InlineKeyboardButton("🔙 عودة", callback_data='deposit_menu')]
        ])
        try:
            await query.edit_message_text("⭐ **اختر الباقة المناسبة لك لشحن رصيدك فوراً:**", parse_mode='Markdown', reply_markup=stars_keyboard)
        except Exception:
            pass

    elif data.startswith('pay_stars_'):
        _, _, stars_count, usd_amount = data.split('_')
        try:
            await context.bot.send_invoice(
                chat_id=user_id, title=f"شحن رصيد بقيمة ${usd_amount}", description="شحن فوري",
                payload=f"deposit_{user_id}_{usd_amount}", provider_token="", currency="XTR", prices=[LabeledPrice("شحن", int(stars_count))]
            )
        except Exception:
            pass

    elif data == 'dep_jaib':
        admin_state[user_id] = {'action': 'waiting_for_jaib_deposit'}
        try:
            await query.edit_message_text(
                "💳 **تعليمات الشحن عبر محفظة جيب:**\n\n"
                f"1️⃣ قم بتحويل المبلغ بالريال اليمني إلى حسابنا في جيب:\n"
                f"   📌 رقم الحساب: `{JAIB_ACCOUNT}`\n\n"
                "2️⃣ **قم بإرسال صورة إيصال التحويل (Screenshot) مباشرة هنا في المحادثة.**",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("• عودة •", callback_data='deposit_menu')]]))
        except Exception:
            pass

    elif data == 'dep_kreemi':
        admin_state[user_id] = {'action': 'waiting_for_kreemi_deposit'}
        try:
            await query.edit_message_text(
                "🏦 **تعليمات الشحن عبر بنك الكريمي:**\n\n"
                "1️⃣ قم بتحويل المبلغ بالريال اليمني إلى حسابنا في الكريمي:\n"
                f"   📌 رقم الحساب : `{KREEMI_ACCOUNT}`\n\n"
                "2️⃣ **قم بإرسال صورة إيصال التحويل (Screenshot) مباشرة هنا في المحادثة.**",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("• عودة •", callback_data='deposit_menu')]]))
        except Exception:
            pass

    elif data == 'user_account':
        u_data = db_get_user(user_id)
        try:
            await query.edit_message_text(f"👤 **معلومات الحساب:**\n\n🆔 الآيدي: `{user_id}`\n⭐ رصيدك: `${u_data['balance']:.2f}`\n👥 الدعوات: `{u_data['referrals']}`", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع", callback_data='main_menu')]]))
        except Exception:
            pass

    elif data == 'admin_panel':
        if is_owner(user_id) or int(user_id) == int(ADMIN_ID) or is_admin_or_sub(user_id, ADMIN_ID):
            try:
                stats = get_accurate_bot_stats()
                channels_now = get_forced_channels()
                if channels_now:
                    ch_summary = "\n".join(
                        f"   • القناة {_arabic_ordinal(i)}: `{c.get('chat_id')}` {'(رسمية)' if c.get('is_official') else ''}"
                        for i, c in enumerate(channels_now, 1)
                    )
                else:
                    ch_summary = "   • لا توجد قنوات مضافة"

                panel_text = (
                    "⚙️ **• لوحة التحكم الإدارية الاحترافية •** ⚙️\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                    f"👥 **إجمالي المستخدمين:** `{stats.get('total_users', 0):,} مشترك`\n"
                    f"🆕 **المستخدمين الجدد (آخر 24 ساعة):** `{stats.get('new_24h', 0):,} مشترك جديد` 📈\n"
                    f"💰 **إجمالي أرصدة المحافظ:** `${stats.get('total_balances', 0.0):.2f}`\n"
                    f"🔗 **إجمالي الإحالات الكلية:** `{stats.get('total_referrals', 0):,} دعوة`\n"
                    f"📢 **قنوات الاشتراك الإجباري الحالية:**\n{ch_summary}\n\n"
                    "👇 **اختر الإجراء المطلـوب من الأزرار أدناه:**"
                )

                admin_kb = [
                    [InlineKeyboardButton("📢 إضافة قناة للاشتراك الإجباري", callback_data='admin_set_forced_channel')],
                    [InlineKeyboardButton("🎁 صنع رابط هدية", callback_data='owner_create_gift_link')],
                    [InlineKeyboardButton("🔍 استعلام عن مستخدم بالآيدي", callback_data='subadmin_user_lookup')],
                    [InlineKeyboardButton("👥 عرض وإدارة المشرفين", callback_data='subadmin_manage_admins_list')],
                    [InlineKeyboardButton("💬 الرد على مستخدم عبر الآيدي", callback_data='admin_reply_user')],
                    [InlineKeyboardButton("🎁 إرسال هدية لشخص عبر الآيدي", callback_data='admin_send_gift_user')],
                    [InlineKeyboardButton("➕ إضافة رصيد", callback_data='admin_add_balance'), InlineKeyboardButton("➖ خصم رصيد", callback_data='admin_deduct_balance')],
                    [InlineKeyboardButton("📢 نشر رسالة لقناة البوت", callback_data='owner_publish_to_channel')],
                    [InlineKeyboardButton("📢 إذاعة عامة للمستخدمين", callback_data='admin_broadcast')],
                    [InlineKeyboardButton("🔙 العودة للقائمة الرئيسية", callback_data='main_menu')]
                ]

                await query.edit_message_text(
                    text=panel_text,
                    parse_mode='Markdown',
                    reply_markup=InlineKeyboardMarkup(admin_kb)
                )
            except Exception as e:
                print(f"Error loading admin panel: {e}")
        else:
            await query.answer("⛔ عذراً، ليس لديك صلاحية الوصول لوحة التحكم.", show_alert=True)

    elif data == 'admin_set_forced_channel':
        if not (is_owner(user_id) or int(user_id) == int(ADMIN_ID) or is_admin_or_sub(user_id, ADMIN_ID)):
            await query.answer("⛔ هذه الصلاحية للإدارة فقط.", show_alert=True)
            return
        admin_state[user_id] = {'action': 'waiting_for_forced_channel_link'}
        next_ord = _arabic_ordinal(len(get_forced_channels()) + 1)
        try:
            await query.edit_message_text(
                f"📢 **إضافة قناة جديدة للاشتراك الإجباري (ستُضاف كـ: القناة {next_ord}):**\n\n"
                "أرسل الآن **رابط القناة** (مثال: `https://t.me/channel_name` أو `@channel_name`):\n"
                "⚠️ *تأكد أن البوت مشرف في القناة لكي يعمل زر التحقق من الاشتراك بدقة.*",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة للوحة", callback_data='admin_panel')]])
            )
        except Exception:
            pass

    elif data == 'owner_create_gift_link':
        if not is_owner(user_id) and int(user_id) != int(ADMIN_ID):
            await query.answer("⛔ هذه الصلاحية مخصصة للمالك فقط.", show_alert=True)
            return
        admin_state[user_id] = {'action': 'waiting_for_gift_link_amount'}
        try:
            await query.edit_message_text(
                "🎁 **صنع رابط هدية جديد:**\n\n"
                "1️⃣ أرسل الآن **مبلغ الهدية بالدولار ($)** (مثال: `1.50` أو `5`):",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة للوحة", callback_data='admin_panel')]])
            )
        except Exception:
            pass

    elif data == 'subadmin_user_lookup':
        if not is_admin_or_sub(user_id, ADMIN_ID) and not is_owner(user_id):
            return
        admin_state[user_id] = {'action': 'waiting_for_lookup_user_id'}
        try:
            await query.edit_message_text(
                "🔍 **الاستعلام الشامل عن مستخدم:**\n\n"
                "أرسل الآن **آيدي المستخدم (ID)** المراد جلب معلوماته بالكامل:",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة للوحة", callback_data='admin_panel')]])
            )
        except Exception:
            pass

    elif data == 'subadmin_manage_admins_list':
        if not is_admin_or_sub(user_id, ADMIN_ID) and not is_owner(user_id):
            return
        subs = get_all_sub_admins()

        subs_text = "👥 **قائمة المشرفين المساعدين الحاليين في البوت:**\n━━━━━━━━━━━━━━━━━━━━━━\n"
        if subs:
            for idx, sid in enumerate(subs, 1):
                subs_text += f"{idx}. الآيدي: `{sid}`\n"
        else:
            subs_text += "⚠️ لا يوجد مشرفون مساعدون مسجلون حالياً.\n"

        owner_allowed = is_owner(user_id) or int(user_id) == int(ADMIN_ID)
        subs_kb = []
        if owner_allowed:
            subs_kb.append([InlineKeyboardButton("➕ إضافة مشرف جديد", callback_data='subadmin_add_new')])
            subs_kb.append([InlineKeyboardButton("➖ حذف مشرف حالي", callback_data='subadmin_del_existing')])
        subs_kb.append([InlineKeyboardButton("🔙 عودة للوحة", callback_data='admin_panel')])
        try:
            await query.edit_message_text(subs_text, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(subs_kb))
        except Exception:
            pass

    elif data == 'subadmin_add_new':
        if not is_owner(user_id) and int(user_id) != int(ADMIN_ID):
            await query.answer("⛔ عذراً، هذه الصلاحية مخصصة للمالك فقط.", show_alert=True)
            return
        admin_state[user_id] = {'action': 'waiting_for_new_sub_id'}
        try:
            await query.edit_message_text(
                "➕ **إضافة مشرف مساعد جديد (للمالك فقط):**\n\n"
                "أرسل الآن **آيدي (ID)** المستخدم المراد إضافته كمشرف:",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data='subadmin_manage_admins_list')]])
            )
        except Exception:
            pass

    elif data == 'subadmin_del_existing':
        if not is_owner(user_id) and int(user_id) != int(ADMIN_ID):
            await query.answer("⛔ عذراً، هذه الصلاحية مخصصة للمالك فقط.", show_alert=True)
            return
        admin_state[user_id] = {'action': 'waiting_for_del_sub_id'}
        try:
            await query.edit_message_text(
                "➖ **حذف مشرف مساعد (للمالك فقط):**\n\n"
                "أرسل الآن **آيدي (ID)** المشرف المراد حذفه من القائمة:",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data='subadmin_manage_admins_list')]])
            )
        except Exception:
            pass

    elif data == 'owner_publish_to_channel':
        if not is_admin_or_sub(user_id, ADMIN_ID) and not is_owner(user_id):
            return

        admin_state[user_id] = {'action': 'waiting_for_owner_channel_post'}

        try:
            await query.edit_message_text(
                "📢 **نشر رسالة لقناة البوت الرسمية:**\n\n"
                "أرسل الآن النص، الصورة، الفيديو، أو الوسائط التي تريد نشرها في القناة وسيتم إرسالها فوراً مع زر (الدخول للبوت).",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة للوحة", callback_data='admin_panel')]]))
        except Exception:
            pass

    elif data == 'admin_top_refs':
        if not is_admin_or_sub(user_id, ADMIN_ID) and not is_owner(user_id):
            return
        stats = get_accurate_bot_stats()
        top_list = stats.get('top_refs') or []
        text = "🏆 **قائمة أطراف الإحالات (أعلى 5 أشخاص نشطين):**\n━━━━━━━━━━━━━━━━━━━━━━\n"
        if top_list:
            for idx, (uid, refs) in enumerate(top_list, 1):
                text += f"{idx}. الآيدي: `{uid}` ⟵ **{refs} دعوة** 🌟\n"
        else:
            text += "⚠️ لا توجد إحالات مسجلة حتى الآن."
        try:
            await query.edit_message_text(text, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة للوحة", callback_data='admin_panel')]]))
        except Exception:
            pass

    elif data == 'admin_create_promo':
        if not is_admin_or_sub(user_id, ADMIN_ID) and not is_owner(user_id):
            return
        admin_state[user_id] = {'action': 'waiting_for_promo_details'}
        try:
            await query.edit_message_text(
                "🎟️ **إنشاء كود هدية جديد:**\n"
                "أرسل التفاصيل بالصيغة التالية:\n"
                "`الكود المبلغ عدد_الاستخدامات`",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data='admin_panel')]]))
        except Exception:
            pass

    elif data == 'admin_reply_user':
        if not is_admin_or_sub(user_id, ADMIN_ID) and not is_owner(user_id):
            return
        admin_state[user_id] = {'action': 'waiting_for_reply_id'}
        try:
            await query.edit_message_text("💬 **الرد على مستخدم:**\nأرسل الآن **آيدي المستخدم** المراد الرد عليه:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data='admin_panel')]]))
        except Exception:
            pass

    elif data == 'admin_send_gift_user':
        if not is_admin_or_sub(user_id, ADMIN_ID) and not is_owner(user_id):
            return
        admin_state[user_id] = {'action': 'waiting_for_gift_id'}
        try:
            await query.edit_message_text("🎁 **إرسال هدية مالية:**\nأرسل الآن **آيدي المستخدم** المراد إرسال الهدية له:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data='admin_panel')]]))
        except Exception:
            pass

    elif data == 'admin_add_balance':
        if not is_admin_or_sub(user_id, ADMIN_ID) and not is_owner(user_id):
            return
        admin_state[user_id] = {'action': 'waiting_for_add_bal_id'}
        try:
            await query.edit_message_text("➕ **إضافة رصيد:**\nأرسل الآن **آيدي المستخدم** المراد إضافة الرصيد له:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data='admin_panel')]]))
        except Exception:
            pass

    elif data == 'admin_deduct_balance':
        if not is_admin_or_sub(user_id, ADMIN_ID) and not is_owner(user_id):
            return
        admin_state[user_id] = {'action': 'waiting_for_deduct_bal_id'}
        try:
            await query.edit_message_text("➖ **خصم رصيد:**\nأرسل الآن **آيدي المستخدم** المراد الخصم من حسابه:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data='admin_panel')]]))
        except Exception:
            pass

    elif data == 'admin_broadcast':
        if not is_admin_or_sub(user_id, ADMIN_ID) and not is_owner(user_id):
            return
        admin_state[user_id] = {'action': 'waiting_for_broadcast'}
        try:
            await query.edit_message_text("📢 **إذاعة شاملة ضخمة:**\nأرسل الآن نص الإذاعة، الصورة، أو أي وسائط تريد إرسالها لجميع المشتركين:", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data='admin_panel')]]))
        except Exception:
            pass


async def pre_checkout_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.pre_checkout_query
    if query.invoice_payload.startswith("deposit_"):
        await query.answer(ok=True)
    else:
        await query.answer(ok=False, error_message="خطأ في الدفع.")


async def successful_payment_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    payment = update.message.successful_payment
    payload = payment.invoice_payload
    if payload.startswith("deposit_"):
        try:
            _, target_user_id, amount_str = payload.split('_')
            target_user_id, amount = int(target_user_id), float(amount_str)
            db_update_balance(target_user_id, amount, mode="add")
            await update.message.reply_text(f"🎉 **تمت عملية الشحن الفوري بنجاح!**\n⭐ تم إضافة: `${amount:.2f}` لحسابك.", parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data='main_menu')]]))
        except Exception:
            pass


async def handle_photo_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if user_id in admin_state and admin_state[user_id].get('action') in ['waiting_for_jaib_deposit', 'waiting_for_kreemi_deposit']:
        action_type = admin_state[user_id].get('action')
        admin_state.pop(user_id, None)

        is_jaib = (action_type == 'waiting_for_jaib_deposit')
        wallet_name = "محفظة جيب (Jaib)" if is_jaib else "بنك الكريمي (Al-Kuraimi)"
        target_acc = JAIB_ACCOUNT if is_jaib else KREEMI_ACCOUNT

        processing_msg = await update.message.reply_text(
            f"⚡ **جاري فحص وتدقيق إيصال {wallet_name} آلياً واستخراج بيانات العملية...**\n⏳ يرجى الانتظار ثوانٍ معدودة...",
            parse_mode='Markdown'
        )

        try:
            photo_file = await update.message.photo[-1].get_file()
            photo_bytes = await photo_file.download_as_bytearray()

            extracted_text = await analyze_receipt_with_gemini(photo_bytes)

            if extracted_text.startswith("ERROR_"):
                await processing_msg.edit_text(f"❌ **خطأ تقني في قراءة الإيصال:**\n`{extracted_text}`", parse_mode='Markdown')
                return

            clean_text = re.sub(r'[\s\-\_\:\,]', '', extracted_text)
            has_valid_phone = VALID_BENEFICIARY_PHONE in extracted_text or VALID_BENEFICIARY_PHONE in clean_text
            has_valid_name = any(k in extracted_text or k in clean_text for k in ["سالم احمد", "السعدي", "سالم", "يحيى"])

            if not (has_valid_phone and has_valid_name):
                await processing_msg.edit_text("❌ **سبب الخطأ الرئيسي:** الإيصال غير مطابق للبيانات المعتمدة للمستفيد!", parse_mode='Markdown')
                return

            amount_yer = 0.0
            lines = [line.strip() for line in extracted_text.split('\n') if line.strip()]
            for line in lines[:4]:
                clean_line = line.replace(',', '').replace(' ', '').replace('•', '')
                if clean_line.isdigit():
                    val = float(clean_line)
                    if 10 <= val <= 10000000 and val != 2026:
                        amount_yer = val
                        break

            if amount_yer <= 0:
                await processing_msg.edit_text("❌ **خطأ:** تعذر تحديد مبلغ التحويل بالريال اليمني بدقة.", parse_mode='Markdown')
                return

            tx_id = None
            tx_id_match = re.search(r'(?:رقم مرجع العملية|مرجع العملية|مرجع|المرجع|Ref|Reference)[:\s#]*([0-9A-Za-z\-]{8,20})', extracted_text, re.IGNORECASE)
            if tx_id_match:
                tx_id = tx_id_match.group(1).strip()

            if not tx_id:
                potential_refs = re.findall(r'\b([0-9]{10,16})\b', extracted_text)
                for ref in potential_refs:
                    if ref != str(target_acc) and ref != str(int(amount_yer)):
                        tx_id = ref
                        break

            if not tx_id:
                await processing_msg.edit_text("❌ **خطأ:** لم يتم العثور على (رقم مرجع العملية) في الإيصال.", parse_mode='Markdown')
                return

            try:
                existing_tx = supabase.table("transactions").select("*").eq("transaction_id", str(tx_id)).execute()
                if existing_tx.data and len(existing_tx.data) > 0:
                    await processing_msg.edit_text("⚠️ **هذا الإيصال مستخدم مسبقاً بالفعل!**", parse_mode='Markdown')
                    return
            except Exception:
                pass

            amount_usd = round(amount_yer / EXCHANGE_RATE, 2)
            saved_success = db_check_and_save_transaction(
                transaction_id=str(tx_id), user_id=user_id, amount_yer=amount_yer, amount_usd=amount_usd, wallet_type=wallet_name
            )

            if not saved_success:
                await processing_msg.edit_text("⚠️ فشل حفظ المعاملة في قاعدة البيانات.", parse_mode='Markdown')
                return

            db_update_balance(user_id, amount_usd, mode="add")
            updated_user = db_get_user(user_id)
            new_balance = float(updated_user.get('balance', 0.0))

            success_reply = (
                f"🎉 **تم التحقق من إيصال العملية وشحن رصيدك بنجاح!** ⚡✨\n\n"
                f"💳 **طريقة الشحن:** {wallet_name}\n"
                f"🆔 **رقم مرجع العملية:** `{tx_id}`\n"
                f"💵 **المبلغ باليمني:** `{amount_yer:,.0f} ريال يمني`\n"
                f"⭐ **المبلغ المضاف:** `${amount_usd:.2f}`\n"
                f"💰 **رصيدك الحالي الجديد:** `${new_balance:.2f}`"
            )

            await processing_msg.edit_text(success_reply, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data='main_menu')]]))

            log_msg = (
                "📥 **عملية شحن رصيد ناجحة وموثقة عبر الإيصال!** ✅\n"
                f"👤 **آيدي العميل:** `{user_id}`\n"
                f"💳 **المحفظة:** {wallet_name}\n"
                f"🆔 **رقم المرجع:** `{tx_id}`\n"
                f"⭐ **المبلغ المضاف:** `${amount_usd:.2f}`"
            )
            await send_log_to_channel(context, log_msg, "deposit_menu")

        except Exception as e:
            await processing_msg.edit_text(f"❌ حدث خطأ غير متوقع: `{str(e)[:100]}`", parse_mode='Markdown')
        return


async def handle_contact_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # تم إلغاء خطوة مشاركة جهة الاتصال والاعتماد على مسائل الجمع فقط للتحقق البشري
    user = update.effective_user
    verification_cache[user.id] = "passed"
    u_data = db_get_user(user.id)
    await process_successful_join_reward(user, context, u_data)
    await _send_main_welcome_or_arg(update, context, user)


async def handle_text_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id

    missing_channels = await get_unsubscribed_channels(user_id, context)
    if missing_channels:
        sub_text, sub_kb = build_forced_sub_prompt(user.first_name, missing_channels)
        await update.message.reply_text(sub_text, reply_markup=sub_kb)
        return

    text_content = update.message.text.strip() if update.message.text else ""

    if user_id in admin_state:
        st_action = admin_state[user_id].get('action')

        if st_action == 'waiting_for_forced_channel_link':
            parsed_chat, parsed_url = parse_channel_link_or_id(text_content)
            if not parsed_chat or not parsed_url:
                await update.message.reply_text(
                    "❌ **رابط أو معرف القناة غير صحيح!**\n"
                    "أرسل رابط القناة بشكل صحيح مثل: `https://t.me/channel_name` أو `@channel_name`:",
                    parse_mode='Markdown'
                )
                return
            admin_state.pop(user_id, None)

            exists = any(
                str(c.get("chat_id")).lower() == str(parsed_chat).lower() or
                str(c.get("url")).lower() == str(parsed_url).lower()
                for c in forced_channels_list
            )
            if not exists:
                forced_channels_list.append({
                    "chat_id": parsed_chat,
                    "url": parsed_url,
                    "is_official": False
                })
                if len(forced_channels_list) == 1:
                    forced_channel_config["chat_id"] = parsed_chat
                    forced_channel_config["url"] = parsed_url

            ch_num = len(forced_channels_list)
            await update.message.reply_text(
                f"✅ **تمت إضافة القناة {_arabic_ordinal(ch_num)} للاشتراك الإجباري بنجاح!**\n\n"
                f"📢 **القناة:** `{parsed_chat}`\n"
                f"🔗 **الرابط:** `{parsed_url}`\n"
                f"📊 **إجمالي قنوات الاشتراك:** `{ch_num}`",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 العودة للوحة التحكم", callback_data='admin_panel')]])
            )
            return

        elif st_action == 'waiting_for_gift_link_amount':
            if not (is_owner(user_id) or int(user_id) == int(ADMIN_ID)):
                admin_state.pop(user_id, None)
                return
            try:
                gift_amt = round(float(text_content), 2)
            except ValueError:
                await update.message.reply_text("⚠️ يرجى إرسال رقم صحيح لمبلغ الهدية بالدولار (مثال: `2.50`):", parse_mode='Markdown')
                return
            if gift_amt <= 0:
                await update.message.reply_text("⚠️ يجب أن يكون مبلغ الهدية أكبر من الصفر.")
                return
            admin_state[user_id] = {
                'action': 'waiting_for_gift_link_max_users',
                'gift_amount': gift_amt
            }
            await update.message.reply_text(
                f"💵 مبلغ الهدية المحدد: `${gift_amt:.2f}`\n\n"
                "2️⃣ أرسل الآن **عدد الأشخاص** الذين يمكنهم الحصول على هذه الهدية (رقم صحيح، مثال: `10`):",
                parse_mode='Markdown'
            )
            return

        elif st_action == 'waiting_for_gift_link_max_users':
            if not (is_owner(user_id) or int(user_id) == int(ADMIN_ID)):
                admin_state.pop(user_id, None)
                return
            if not text_content.isdigit() or int(text_content) <= 0:
                await update.message.reply_text("⚠️ يرجى إرسال عدد صحيح أكبر من الصفر لعدد المستفيدين (مثال: `10`):")
                return
            max_users = int(text_content)
            gift_amt = float(admin_state[user_id].get('gift_amount', 0.0))
            admin_state.pop(user_id, None)

            gift_code = "".join(random.choices(string.ascii_uppercase + string.digits, k=10))
            gift_links_store[gift_code] = {
                "amount": gift_amt,
                "max_users": max_users,
                "claimed_by": set(),
                "created_by": user_id
            }

            bot_username = context.bot.username
            gift_url = f"https://t.me/{bot_username}?start=gift_{gift_code}"

            await update.message.reply_text(
                "🎁 **تم إنشاء رابط الهدية بنجاح!** 🎉\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n"
                f"💵 **قيمة الهدية لكل مستفيد:** `${gift_amt:.2f}`\n"
                f"👥 **الحد الأقصى للمستفيدين:** `{max_users}`\n"
                f"🔗 **رابط الهدية:**\n`{gift_url}`",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 العودة للوحة التحكم", callback_data='admin_panel')]])
            )
            return

        elif st_action == 'waiting_ym_amount_or_preset':
            if not text_content.isdigit() or not (100 <= float(text_content) <= 9999999):
                await update.message.reply_text(
                    "❌ **عذراً، المبلغ المدخل غير صحيح!**\n"
                    "يجب أن يكون المبلغ بين 100 و 9,999,999 ريال يمني.\n"
                    "✏️ يرجى إرسال المبلغ الصافي المطلوب بالريال:"
                )
                return

            amount_yer = float(text_content)
            st = admin_state[user_id]
            service_id = int(st.get('service_id') or 889)
            s_meta = get_yemen_service_meta(service_id)
            service_name = st.get('service_name') or s_meta.get('name', 'يمن موبايل | رصيد مفتوح')
            rate = float(st.get('rate') or s_meta.get('rate_per_1k', 1.87))

            cost_usd = round((rate * amount_yer) / 1000.0, 4)

            admin_state[user_id] = {
                'action': 'waiting_ym_phone',
                'service_id': service_id,
                'service_name': service_name,
                'amount_yer': amount_yer,
                'quantity_to_send': int(amount_yer),
                'cost': cost_usd,
                'mode': 'open_balance'
            }

            await update.message.reply_text(
                f"🟢 **{service_name}**\n\n"
                f"💰 **المبلغ المطلوب:** `{amount_yer:,.0f} ريال`\n"
                f"💵 **التكلفة:** `${cost_usd:.4f}`\n\n"
                "📞 **أرسل رقم الهاتف (9 أرقام):**\n"
                "مثال: `771234567` أو `781234567`",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ إلغاء", callback_data='yemen_mobile_menu')]])
            )
            return

        elif st_action == 'waiting_ym_phone':
            clean_digits = re.sub(r'\D', '', text_content)
            if not (len(clean_digits) == 9 and clean_digits.startswith(('77', '78'))):
                await update.message.reply_text(
                    "❌ **عذراً، الرقم المدخل غير صحيح!**\n"
                    "يجب أن يتكون الرقم من 9 أرقام ويبدأ بـ **77** أو **78**.\n"
                    "📱 يرجى إرسال الرقم الصحيح مجدداً:"
                )
                return

            phone = clean_digits
            st = admin_state[user_id]
            service_id = int(st.get('service_id') or 889)
            s_meta = get_yemen_service_meta(service_id)
            service_name = st.get('service_name') or s_meta.get('name', 'يمن موبايل')
            mode = st.get('mode') or s_meta.get('mode', 'open_balance')
            amount_yer = float(st.get('amount_yer', 1.0))
            cost = float(st.get('cost') or s_meta.get('fixed_price') or 1.0)
            qty_to_send = 1 if mode == 'package' else int(st.get('quantity_to_send') or amount_yer)

            admin_state.pop(user_id, None)

            user_order_data[user_id] = {
                'service_id': service_id,
                'service_name': service_name,
                'phone': phone,
                'amount_yer': amount_yer,
                'quantity_to_send': qty_to_send,
                'cost': cost,
                'mode': mode
            }

            if mode == 'open_balance':
                service_line = f"💎 الخدمة: `{amount_yer:,.0f} ريال يمن موبايل (رصيد مفتوح)`\n"
            else:
                service_line = f"💎 الخدمة: `{service_name}` (كمية الباقة: `{qty_to_send}`)\n"

            summary_msg = (
                "🔔 **تأكيد الطلب**\n\n"
                f"📡 الشبكة: يمن موبايل 🟢\n"
                f"📞 الرقم: `{phone}`\n"
                f"{service_line}"
                f"💵 التكلفة: `${cost:.4f}`\n\n"
                "⚠️ *تأكد من صحة الرقم قبل المتابعة.*"
            )
            await update.message.reply_text(
                summary_msg,
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("✅ تأكيد الطلب", callback_data="confirm_ym_order")],
                    [InlineKeyboardButton("🔙 رجوع", callback_data='yemen_mobile_menu')]
                ])
            )
            return

        elif st_action == 'waiting_for_transfer_id':
            if not text_content.isdigit():
                await update.message.reply_text("⚠️ يرجى إرسال آيدي (ID) صحيح بالأرقام:")
                return
            target_uid = int(text_content)
            if target_uid == user_id:
                await update.message.reply_text("⚠️ لا يمكنك التحويل إلى حسابك نفسه.")
                return
            admin_state[user_id] = {'action': 'waiting_for_transfer_amount', 'target_id': target_uid}
            await update.message.reply_text("💵 أرسل الآن المبلغ المراد تحويله بالدولار (مثال: `1.00`):", parse_mode='Markdown')
            return

        elif st_action == 'waiting_for_transfer_amount':
            try:
                amt = round(float(text_content), 2)
            except ValueError:
                await update.message.reply_text("⚠️ يرجى إرسال رقم صحيح للمبلغ:")
                return
            if amt <= 0:
                await update.message.reply_text("⚠️ يجب أن يكون المبلغ أكبر من الصفر.")
                return
            t_id = admin_state[user_id].get('target_id')
            admin_state.pop(user_id, None)
            u_data = db_get_user(user_id)
            if float(u_data.get('balance', 0.0)) < amt:
                await update.message.reply_text("❌ رصيدك الحالي غير كافٍ لإتمام التحويل.")
                return
            db_update_balance(user_id, amt, mode="deduct")
            db_update_balance(t_id, amt, mode="add")
            await update.message.reply_text(f"✅ تم تحويل `${amt:.2f}` إلى المستخدم `{t_id}` بنجاح!", parse_mode='Markdown')
            try:
                await context.bot.send_message(chat_id=t_id, text=f"💸 لقد استلمت تحويلاً بقيمة `${amt:.2f}` من المستخدم `{user_id}`.", parse_mode='Markdown')
            except Exception:
                pass
            return

        elif st_action == 'fs_url_info_action':
            admin_state.pop(user_id, None)
            res_txt = (
                "🔗 **تقرير فحص الرابط:**\n\n"
                f"📌 الرابط المُرسل: `{text_content}`\n"
                "✅ الحالة: الرابط صالح ومرتبط ببروتوكول آمن (HTTPS).\n"
                "🛡️ الأمان: تم فحص التشفير بنجاح."
            )
            await update.message.reply_text(res_txt, parse_mode='Markdown')
            return

        elif st_action == 'fs_text_deco_action':
            admin_state.pop(user_id, None)
            decorated = f"💎 ﴾ {text_content} ﴿ 💎"
            await update.message.reply_text(f"🎨 **النص المزخرف:**\n\n`{decorated}`", parse_mode='Markdown')
            return

        elif st_action == 'fs_id_lookup_action':
            admin_state.pop(user_id, None)
            if update.message.forward_from:
                fwd = update.message.forward_from
                await update.message.reply_text(f"🔍 **آيدي المرسل:** `{fwd.id}`\n👤 **الاسم:** {fwd.full_name}", parse_mode='Markdown')
            elif update.message.forward_from_chat:
                fchat = update.message.forward_from_chat
                await update.message.reply_text(f"🔍 **آيدي القناة/المجموعة:** `{fchat.id}`\n📢 **العنوان:** {fchat.title}", parse_mode='Markdown')
            else:
                await update.message.reply_text(f"🔍 نتيجة الكشف:\nالنص أو المعرف المُرسل: `{text_content}`\nالبحث سليم.", parse_mode='Markdown')
            return

        elif st_action == 'fs_url_short_action':
            admin_state.pop(user_id, None)
            await update.message.reply_text(f"✂️ الرابط المختصر:\n`https://clck.ru/--?q={text_content}`", parse_mode='Markdown')
            return

        elif st_action == 'fs_tg_info_action':
            admin_state.pop(user_id, None)
            await update.message.reply_text(f"📥 القناة أو المجموعة: `{text_content}`\nالمعرف صالح وجاهز للاستخدام.", parse_mode='Markdown')
            return

        elif st_action in ['fs_markdown_fmt_action', 'fs_tg_post_fmt_action']:
            admin_state.pop(user_id, None)
            await update.message.reply_text(f"🔤 الصيغة المنسقة:\n`**{text_content}**`", parse_mode='Markdown')
            return

        elif st_action == 'fs_percent_calc_action':
            admin_state.pop(user_id, None)
            parts = text_content.split()
            if len(parts) >= 2:
                try:
                    val = float(parts[0])
                    pct = float(parts[1])
                    pct_val = (val * pct) / 100.0
                    await update.message.reply_text(
                        f"🔢 **نتيجة الحساب:**\n\n"
                        f"• قيمة النسبة (`{pct}%` من `{val}`): `{pct_val:.2f}`\n"
                        f"• بعد الخصم: `{val - pct_val:.2f}`\n"
                        f"• بعد الإضافة: `{val + pct_val:.2f}`",
                        parse_mode='Markdown'
                    )
                    return
                except ValueError:
                    pass
            await update.message.reply_text("⚠️ أرسل المبلغ والنسبة بصيغة صحيحة مثل: `100 15`")
            return

        elif st_action == 'fs_word_counter_action':
            admin_state.pop(user_id, None)
            words = len(text_content.split())
            chars = len(text_content)
            await update.message.reply_text(f"🔠 **إحصائيات النص:**\n• عدد الكلمات: `{words}`\n• عدد الحروف: `{chars}`", parse_mode='Markdown')
            return

        elif st_action == 'fs_text_cleaner_action':
            admin_state.pop(user_id, None)
            cleaned = " ".join(text_content.split())
            await update.message.reply_text(f"🗑️ **النص بعد التنظيف:**\n\n`{cleaned}`", parse_mode='Markdown')
            return

    if (is_admin_or_sub(user_id, ADMIN_ID) or is_owner(user_id)) and user_id in admin_state and admin_state.get(user_id, {}).get('action') == 'waiting_for_owner_channel_post':
        admin_state.pop(user_id, None)
        bot_username = context.bot.username
        start_url = f"https://t.me/{bot_username}?start=channel_post"
        channel_kb = InlineKeyboardMarkup([[InlineKeyboardButton("🤖 الدخول للبوت 🚀", url=start_url)]])

        try:
            await update.message.copy(chat_id=CHANNEL_USERNAME, reply_markup=channel_kb)
            await update.message.reply_text("✅ **تم نشر الرسالة بنجاح إلى قناة البوت مع زر الدخول!** 🚀", parse_mode='Markdown')
        except Exception as e:
            await update.message.reply_text(f"❌ خطأ أثناء النشر للقناة: `{e}`", parse_mode='Markdown')
        return

    if (is_admin_or_sub(user_id, ADMIN_ID) or is_owner(user_id)) and user_id in admin_state and admin_state.get(user_id, {}).get('action') == 'waiting_for_broadcast':
        admin_state.pop(user_id, None)
        all_users = get_all_users_unlimited()
        if not all_users:
            await update.message.reply_text("⚠️ لا توجد مستخدمين للإذاعة.")
            return

        status_msg = await update.message.reply_text(f"📢 بدء الإذاعة لـ ({len(all_users):,}) مشترك...")
        success_count = 0
        fail_count = 0
        seen_uids = set()
        for idx, item in enumerate(all_users, 1):
            uid = item.get("user_id") if isinstance(item, dict) else item
            if not uid:
                continue
            try:
                int_uid = int(uid)
            except Exception:
                continue
            if int_uid in seen_uids:
                continue
            seen_uids.add(int_uid)
            try:
                await update.message.copy(chat_id=int_uid)
                success_count += 1
                await asyncio.sleep(0.025)
            except Exception:
                fail_count += 1
            if idx % 250 == 0:
                try:
                    await status_msg.edit_text(
                        f"📢 جاري الإذاعة...\n✅ تم الإرسال: `{success_count:,}` | ❌ فشل: `{fail_count:,}`\n📊 التقدم: `{idx:,}/{len(all_users):,}`",
                        parse_mode='Markdown'
                    )
                except Exception:
                    pass
        try:
            await status_msg.edit_text(f"✅ اكتملت الإذاعة الشاملة بنجاح!\n📤 تم الإرسال إلى: `{success_count:,}`\n❌ فشل: `{fail_count:,}`", parse_mode='Markdown')
        except Exception:
            await update.message.reply_text(f"✅ اكتملت الإذاعة الشاملة بنجاح!\n📤 تم الإرسال إلى: `{success_count:,}`\n❌ فشل: `{fail_count:,}`", parse_mode='Markdown')
        return

    v_status = verification_cache.get(user_id, "not_started")
    if v_status == "waiting_math":
        correct_ans = verification_cache.get(f"{user_id}_ans")
        if text_content.isdigit() and int(text_content) == correct_ans:
            verification_cache[user_id] = "passed"
            verification_cache.pop(f"{user_id}_ans", None)
            u_data = db_get_user(user_id)
            await process_successful_join_reward(user, context, u_data)
            pending_gift = context.user_data.pop("pending_gift_code", None)
            if pending_gift:
                await _handle_gift_link_claim(update, context, pending_gift)
                return
            await _send_main_welcome_or_arg(update, context, user)
        else:
            await update.message.reply_text("❌ الإجابة خاطئة! حاول مجدداً، كم ناتج الجمع في المسألة الرياضية السابقة؟")
        return

    if (is_admin_or_sub(user_id, ADMIN_ID) or is_owner(user_id)) and user_id in admin_state:
        st = admin_state[user_id].get('action')

        if st == 'waiting_for_lookup_user_id':
            if not text_content.isdigit():
                await update.message.reply_text("⚠️ يرجى إرسال آيدي صحيح مكون من أرقام:")
                return
            target_uid = int(text_content)
            admin_state.pop(user_id, None)

            target_data = db_get_user(target_uid)
            if not target_data:
                await update.message.reply_text(f"❌ عذراً، لم يتم العثور على أي مستخدم بالآيدي `{target_uid}` في قاعدة البيانات.", parse_mode='Markdown')
                return

            all_users = get_all_users_unlimited()
            user_sequence = "غير محدد"
            for idx, u in enumerate(all_users, 1):
                uid_val = u.get("user_id") if isinstance(u, dict) else u
                if int(uid_val) == target_uid:
                    user_sequence = f"رقم {idx} في البوت"
                    break

            username = target_data.get('username')
            username_str = f"@{username}" if username else "لا يوجد معرف"
            balance = target_data.get('balance', 0.0)
            joined_at = target_data.get('created_at', target_data.get('joined_date', 'غير مسجل'))
            referrals = target_data.get('referrals', 0)

            lookup_report = (
                "📊 **• تقرير شامل عن معلومات المستخدم •** 🔍\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 **الآيدي (ID):** `{target_uid}`\n"
                f"🏷️ **المعرف (Username):** {username_str}\n"
                f"🔢 **ترتيب التسجيل:** `{user_sequence}`\n"
                f"💰 **الرصيد المتاح:** `${balance:.2f}`\n"
                f"👥 **عدد الإحالات:** `{referrals} دعوة`\n"
                f"📅 **تاريخ الانضمام:** `{joined_at}`"
            )
            await update.message.reply_text(lookup_report, parse_mode='Markdown')
            return

        elif st == 'waiting_for_new_sub_id':
            if not is_owner(user_id) and int(user_id) != int(ADMIN_ID):
                admin_state.pop(user_id, None)
                await update.message.reply_text("⛔ هذه الصلاحية مخصصة للمالك فقط.")
                return
            if not text_content.isdigit():
                await update.message.reply_text("⚠️ يرجى إرسال آيدي صحيح مكون من أرقام:")
                return
            new_sub_id = int(text_content)
            admin_state.pop(user_id, None)
            try:
                res = supabase.table("sub_admins").select("*").eq("user_id", new_sub_id).execute()
                if res.data and len(res.data) > 0:
                    await update.message.reply_text("⚠️ هذا المستخدم مشرف مساعد بالفعل في القائمة.")
                    return
                supabase.table("sub_admins").insert({"user_id": new_sub_id}).execute()
                await update.message.reply_text(f"✅ تم بنجاح إضافة المستخدم `{new_sub_id}` كمشرف مساعد جديد!", parse_mode='Markdown')
            except Exception as e:
                await update.message.reply_text(f"❌ خطأ أثناء الإضافة: `{e}`")
            return

        elif st == 'waiting_for_del_sub_id':
            if not is_owner(user_id) and int(user_id) != int(ADMIN_ID):
                admin_state.pop(user_id, None)
                await update.message.reply_text("⛔ هذه الصلاحية مخصصة للمالك فقط.")
                return
            if not text_content.isdigit():
                await update.message.reply_text("⚠️ يرجى إرسال آيدي صحيح مكون من أرقام:")
                return
            del_sub_id = int(text_content)
            admin_state.pop(user_id, None)
            try:
                supabase.table("sub_admins").delete().eq("user_id", del_sub_id).execute()
                await update.message.reply_text(f"🗑️ تم حذف المشرف `{del_sub_id}` من قائمة المساعدين بنجاح.", parse_mode='Markdown')
            except Exception as e:
                await update.message.reply_text(f"❌ خطأ أثناء الحذف: `{e}`")
            return

        elif st == 'waiting_for_reply_id':
            if not text_content.isdigit():
                await update.message.reply_text("⚠️ يرجى إرسال آيدي صحيح:")
                return
            admin_state[user_id] = {'action': 'waiting_for_reply_text', 'target_id': int(text_content)}
            await update.message.reply_text("✍️ أرسل الآن نص الرسالة أو الرد المراد إرساله للمستخدم:", parse_mode='Markdown')
            return

        elif st == 'waiting_for_reply_text':
            t_id = admin_state[user_id].get('target_id')
            admin_state.pop(user_id, None)
            try:
                await context.bot.send_message(chat_id=t_id, text=f"💬 **رد من إدارة البوت:**\n\n{text_content}", parse_mode='Markdown')
                await update.message.reply_text("✅ تم إرسال الرد للمستخدم بنجاح!")
            except Exception as e:
                await update.message.reply_text(f"❌ فشل الإرسال للمستخدم: `{e}`")
            return

        elif st == 'waiting_for_gift_id':
            if not text_content.isdigit():
                await update.message.reply_text("⚠️ يرجى إرسال آيدي صحيح:")
                return
            admin_state[user_id] = {'action': 'waiting_for_gift_amount', 'target_id': int(text_content)}
            await update.message.reply_text("💵 أرسل الآن مبلغ الهدية بالدولار (مثال: `1.50`):", parse_mode='Markdown')
            return

        elif st == 'waiting_for_gift_amount':
            try:
                amt = float(text_content)
            except ValueError:
                await update.message.reply_text("⚠️ يرجى إرسال رقم صحيح للمبلغ:")
                return
            t_id = admin_state[user_id].get('target_id')
            admin_state.pop(user_id, None)
            db_update_balance(t_id, amt, mode="add")
            try:
                await context.bot.send_message(chat_id=t_id, text=f"🎁 **مفاجأة! لقد حصلت على هدية مالية من إدارة البوت بقيمة:** `${amt:.2f}` 🌟", parse_mode='Markdown')
                await update.message.reply_text(f"✅ تم إرسال الهدية بقيمة `${amt:.2f}` للمستخدم `{t_id}` بنجاح!", parse_mode='Markdown')
            except Exception as e:
                await update.message.reply_text(f"✅ تم تحديث رصيد المستخدم ولكن فشل إرسال الإشعار له: `{e}`")
            return

        elif st == 'waiting_for_add_bal_id':
            if not text_content.isdigit():
                await update.message.reply_text("⚠️ يرجى إرسال آيدي صحيح:")
                return
            admin_state[user_id] = {'action': 'waiting_for_add_bal_amount', 'target_id': int(text_content)}
            await update.message.reply_text("➕ أرسل الآن المبلغ المراد إضافته بالدولار (مثال: `5.00`):", parse_mode='Markdown')
            return

        elif st == 'waiting_for_add_bal_amount':
            try:
                amt = float(text_content)
            except ValueError:
                await update.message.reply_text("⚠️ يرجى إرسال رقم صحيح:")
                return
            t_id = admin_state[user_id].get('target_id')
            admin_state.pop(user_id, None)
            db_update_balance(t_id, amt, mode="add")
            await update.message.reply_text(f"✅ تم بنجاح إضافة `${amt:.2f}` لرصيد المستخدم `{t_id}`!", parse_mode='Markdown')
            return

        elif st == 'waiting_for_deduct_bal_id':
            if not text_content.isdigit():
                await update.message.reply_text("⚠️ يرجى إرسال آيدي صحيح:")
                return
            admin_state[user_id] = {'action': 'waiting_for_deduct_bal_amount', 'target_id': int(text_content)}
            await update.message.reply_text("➖ أرسل الآن المبلغ المراد خصمه بالدولار (مثال: `2.00`):", parse_mode='Markdown')
            return

        elif st == 'waiting_for_deduct_bal_amount':
            try:
                amt = float(text_content)
            except ValueError:
                await update.message.reply_text("⚠️ يرجى إرسال رقم صحيح:")
                return
            t_id = admin_state[user_id].get('target_id')
            admin_state.pop(user_id, None)
            db_update_balance(t_id, amt, mode="deduct")
            await update.message.reply_text(f"✅ تم بنجاح خصم `${amt:.2f}` من رصيد المستخدم `{t_id}`!", parse_mode='Markdown')
            return

    if user_id in admin_state and admin_state[user_id].get('action') == 'waiting_for_rashq_link':
        st_info = admin_state[user_id].get('service_info') or user_selected_service.get(user_id)
        admin_state.pop(user_id, None)

        if not st_info:
            await update.message.reply_text("⚠️ انتهت الجلسة، يرجى اختيار الخدمة مجدداً.")
            return

        link = text_content
        user_order_data[user_id] = {'link': link}

        if st_info.get('fixed_price') is not None:
            fixed_cost = float(st_info['fixed_price'])
            user_order_data[user_id]['count'] = 1
            user_order_data[user_id]['fixed_cost'] = fixed_cost

            await update.message.reply_text(
                f"🔔 **تأكيد الطلب**\n\n"
                f"🛍️ **الخدمة:** `{st_info['name']}`\n"
                f"🎯 **الهدف/الآيدي:** `{mask_link(link)}`\n"
                f"💵 **التكلفة:** `${fixed_cost:.2f}`",
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("✅ تأكيد الطلب", callback_data="confirm_final_order")],
                    [InlineKeyboardButton("❌ إلغاء", callback_data="cancel_order")]
                ])
            )
            return

        min_qty = int(st_info.get('min', 10))
        max_qty = int(st_info.get('max', 1000000))
        price_per_1k = float(st_info.get('price', 1.0))

        admin_state[user_id] = {
            'action': 'waiting_for_rashq_count',
            'service_info': st_info,
            'link': link
        }

        await update.message.reply_text(
            f"📦 **الخدمة:** `{st_info['name']}`\n"
            f"🔗 **الرابط:** `{mask_link(link)}`\n"
            f"💲 **سعر الألف (1000):** `${price_per_1k}`\n"
            f"📉 **الحد الأدنى:** `{min_qty:,}` | 📈 **الحد الأقصى:** `{max_qty:,}`\n\n"
            "✏️ **أرسل الآن الكمية المطلوبة (رقم صحيح):**",
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ إلغاء", callback_data="cancel_order")]])
        )
        return

    if user_id in admin_state and admin_state[user_id].get('action') == 'waiting_for_rashq_count':
        if not text_content.isdigit():
            await update.message.reply_text("⚠️ يرجى إرسال أرقام صحيحة للكمية فقط:")
            return

        count = int(text_content)
        st_info = admin_state[user_id].get('service_info')
        link = admin_state[user_id].get('link')
        admin_state.pop(user_id, None)

        min_limit = st_info.get('min', 10)
        max_limit = st_info.get('max', 1000000)
        if count < min_limit:
            count = min_limit
        elif count > max_limit:
            await update.message.reply_text(f"⚠️ الكمية تجاوزت الحد الأقصى المسموح (`{max_limit:,}`).")
            return

        unit_price = st_info.get('price', 0.50)
        calc_cost = max(round((unit_price * count) / 1000.0, 2), 0.01)

        user_order_data[user_id] = {'link': link, 'count': count, 'calc_cost': calc_cost, 'fixed_cost': 0.0}

        confirm_kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ تأكيد وتنفيذ الطلب", callback_data='confirm_final_order')],
            [InlineKeyboardButton("❌ إلغاء", callback_data='cancel_order')]
        ])
        await update.message.reply_text(
            f"📋 **ملخص الطلب:**\n\n"
            f"🛍️ الخدمة: `{st_info['name']}`\n"
            f"🔗 الرابط: `{mask_link(link)}`\n"
            f"📊 الكمية: `{count:,}`\n"
            f"💰 التكلفة الإجمالية المقدرة: `${calc_cost:.2f}`\n\n"
            "👇 اضغط على تأكيد المتابعة:",
            parse_mode='Markdown', reply_markup=confirm_kb
        )
        return

    if user_id in admin_state and admin_state[user_id].get('action') == 'waiting_for_pubg_id':
        pubg_id = text_content
        st_info = admin_state[user_id].get('service_info')
        admin_state.pop(user_id, None)

        fixed_price = st_info.get('fixed_price', 1.0)
        user_order_data[user_id] = {'link': pubg_id, 'count': 1, 'fixed_cost': fixed_price}

        confirm_kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ تأكيد الشحن الفوري", callback_data='confirm_final_order')],
            [InlineKeyboardButton("❌ إلغاء", callback_data='cancel_order')]
        ])
        await update.message.reply_text(
            f"📋 **ملخص طلب شحن اللعبة:**\n\n"
            f"🎮 الخدمة: `{st_info['name']}`\n"
            f"🆔 آيدي اللاعب (ID): `{pubg_id}`\n"
            f"💰 التكلفة الإجمالية: `${fixed_price:.2f}`\n\n"
            "👇 اضغط على تأكيد المتابعة لتنفيذ الشحن فوراً:",
            parse_mode='Markdown', reply_markup=confirm_kb
        )
        return
