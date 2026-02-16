from telethon import TelegramClient, events, Button, functions
import asyncio
import os
import re

# --- [ الإعدادات الأساسية - املأ بياناتك هنا ] ---
BOT_TOKEN = '8485892662:AAFey7g4EHkAPtapiF31AlWfKj-WTWEjU5Q' # توكن بوتك
ADMIN_ID = 1487040062            # آيديك المطور الأساسي
MY_USERNAME = "@D_8_5"           # يوزرك لتحويل النقاط
API_ID = 31370542                # API ID الخاص بك
API_HASH = 'a22e1dfbc0d63b4d8919eb9e880eb4a4'

# --- [ المتغيرات العامة ] ---
admins = [ADMIN_ID]              # قائمة الأدمنية
collect_delay = 5                # وقت التأخير الافتراضي بالثواني
is_collecting = False            # حالة التجميع
target_bots = ["@D900_BOT", "@YYTOBTbot", "@hhkra074bot", "@MHDN313bot", "@yynnurybot"] # البوتات المستهدفة

# إنشاء ملفات الجلسات
if not os.path.exists('sessions'): os.makedirs('sessions')

# تشغيل بوت الإدارة
bot = TelegramClient('manager', API_ID, API_HASH).start(bot_token=BOT_TOKEN)

# --- [ لوحة التحكم الرئيسية ] ---
@bot.on(events.NewMessage(pattern='/start'))
async def start(event):
    if event.sender_id not in admins: return
    
    buttons = [
        [Button.inline("- اضافه حساب ➕", "add_acc"), Button.inline("- مسح حساب ➖", "del_acc")],
        [Button.inline("- تشغيل التجميع ✅", "start_collect"), Button.inline("- ايقاف التجميع 🛑", "stop_collect")],
        [Button.inline("- إضافة أدمن 👤", "add_admin"), Button.inline("- مسح أدمن 🗑️", "del_admin")],
        [Button.inline("- سرعه التجميع (ثواني) 🕙", "set_speed"), Button.inline("- تحويل النقاط 💸", "transfer_points")],
        [Button.url("المطور", f"https://t.me/{MY_USERNAME.replace('@','')}")]
    ]
    
    await event.respond(
        f"**أهلاً بك في لوحة تحكم السورس ⚡**\n\n"
        f"- السرعة الحالية: {collect_delay} ثانية\n"
        f"- عدد الأدمنية: {len(admins)}\n"
        f"- عدد الحسابات المربوطة: {len([s for s in os.listdir('sessions') if s.endswith('.session')])}",
        buttons=buttons
    )

# --- [ محرك التجميع الذكي والمزخرف ] ---
async def collect_engine(phone_session):
    global is_collecting, collect_delay
    client = TelegramClient(f"sessions/{phone_session}", API_ID, API_HASH)
    await client.connect()
    
    for target in target_bots:
        if not is_collecting: break
        await client.send_message(target, "/start")
        await asyncio.sleep(collect_delay)

        @client.on(events.NewMessage(from_users=target))
        async def handler(event):
            if not is_collecting: return
            msg = event.raw_text
            
            # 1. تخطي الاشتراك الإجباري الأولي
            if "اشترك" in msg or "قناة" in msg or "عليك الاشتراك" in msg:
                ch = re.search(r't\.me/([\w\d_+/-]+)', msg) or re.search(r'@([\w\d_]+)', msg)
                if ch:
                    try: 
                        await client(functions.channels.JoinChannelRequest(ch.group(1)))
                        await client.send_message(target, "/start")
                        return
                    except: pass

            # 2. التعامل مع الأزرار المزخرفة بالتسلسل (تجميع -> اشتراك -> تحقق)
            if event.reply_markup:
                for row in event.reply_markup.rows:
                    for btn in row.buttons:
                        # دعم البحث الجزئي للكلمات المزخرفة
                        if "تجميع" in btn.text:
                            await event.click(btn)
                            await asyncio.sleep(2)
                            return
                        elif "الاشتراك" in btn.text or "القنوات" in btn.text:
                            await event.click(btn)
                            await asyncio.sleep(2)
                            return
                        elif "تحقق" in btn.text or "تم" in btn.text:
                            await event.click(btn)
                            return

            # 3. الانضمام للقنوات وتأكيد النقاط
            if "اشترك في القناة" in msg or "انضم" in msg:
                ch_join = re.search(r't\.me/([\w\d_+/-]+)', msg) or re.search(r'@([\w\d_]+)', msg)
                if ch_join:
                    try:
                        await client(functions.channels.JoinChannelRequest(ch_join.group(1)))
                        await asyncio.sleep(collect_delay)
                        await event.click(0) # ضغط أول زر (غالباً تحقق)
                    except:
                        if event.reply_markup: await event.click(1) # ضغط التالي إذا كانت القناة محظورة

    await client.run_until_disconnected()

# --- [ معالجة الطلبات والأزرار ] ---
@bot.on(events.CallbackQuery)
async def callbacks(event):
    global is_collecting, collect_delay, admins
    if event.sender_id not in admins: return
    data = event.data.decode('utf-8')

    if data == "add_acc":
        async with bot.conversation(event.sender_id) as conv:
            await conv.send_message("📞 أرسل الرقم (مثال: +964...):")
            phone = (await conv.get_response()).text
            client = TelegramClient(f"sessions/{phone}", API_ID, API_HASH)
            await client.connect()
            try:
                await client.send_code_request(phone)
                await conv.send_message("📥 أرسل الكود:")
                code = (await conv.get_response()).text
                await client.sign_in(phone, code)
                await conv.send_message(f"✅ تم ربط {phone}")
            except Exception as e: await conv.send_message(f"❌ خطأ: {e}")
            await client.disconnect()

    elif data == "set_speed":
        async with bot.conversation(event.sender_id) as conv:
            await conv.send_message("🕙 أرسل عدد الثواني للفاصل الزمني:")
            speed = (await conv.get_response()).text
            if speed.isdigit():
                collect_delay = int(speed)
                await conv.send_message(f"✅ تم الضبط على {speed} ثانية.")

    elif data == "add_admin":
        async with bot.conversation(event.sender_id) as conv:
            await conv.send_message("👤 أرسل آيدي الأدمن الجديد:")
            new_id = (await conv.get_response()).text
            if new_id.isdigit(): admins.append(int(new_id)); await conv.send_message("✅ تم الإضافة.")

    elif data == "start_collect":
        is_collecting = True
        await event.answer("✅ بدأ التجميع في كافة الحسابات...", alert=True)
        for s in os.listdir('sessions'):
            if s.endswith('.session'):
                asyncio.create_task(collect_engine(s.replace('.session','')))

    elif data == "stop_collect":
        is_collecting = False
        await event.edit("🛑 تم إيقاف التجميع.")

print("السورس المدمج يعمل الآن بنجاح..")
bot.run_until_disconnected()
