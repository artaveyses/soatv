import os
import json
import asyncio
import discord
from discord.ext import commands
from dotenv import load_dotenv

# ============================================================
# ТОКЕН
# ============================================================

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    print("❌ Не найден DISCORD_TOKEN в файле .env")
    raise SystemExit

# ============================================================
# СЕРВЕР И КАНАЛЫ
# ============================================================

GUILD_ID = 1539367774432923689

JOIN_CHANNEL_ID = 1539372514675789984
APPLICATION_CATEGORY_ID = 1539371451206078534
ROSTER_CHANNEL_ID = 1539426933433958431
TRANSFER_CHANNEL_ID = 1539687471854522438

# Канал архива рассмотренных заявок
APPLICATION_ARCHIVE_CHANNEL_ID = 1539372879731359844

COMMON_PARTY_ROLE_ID = 1539413679232131072

MESSAGE_FILE = "message_id.json"
PANEL_FILE = "transfer_panel.json"
JOIN_PANEL_FILE = "join_panel.json"

EMBED_IMAGE_URL = (
    "https://cdn.discordapp.com/attachments/"
    "1540465100316475424/1540466080957337731/"
    "ChatGPT_Image_20_._2026_._14_25_42.png"
    "?ex=6a8a0e56&is=6a88bcd6"
    "&hm=c0a2677f5c82f91d7a34b7e3375b12999144ecefbf7b4b13ce8abbd6b3f9fd9a"
)

# ============================================================
# ПАРТИИ
# ============================================================

PARTIES = {
    "Единые Люди": {
        "emoji": "👥",
        "chairman_role": 1539368046790180914,
        "deputy_role": 1539368112913383444,
        "member_role": 1539368577243553854,
        "hr_role": 1539377893283725332,

        # Роль, которую бот ТЕГАЕТ в заявке
        "ping_role": 1539372162526482442,

        "hr_name": "Начальник Отдела Кадров"
    },

    "Старые Люди": {
        "emoji": "🧓",
        "chairman_role": 1539369993622523959,
        "deputy_role": 1539415975391264848,
        "member_role": 1539414044954595348,
        "hr_role": 1539662127344914512,

        # Роль, которую бот ТЕГАЕТ в заявке
        "ping_role": 1539422365287456799,

        "hr_name": "Начальник Отдела Кадров"
    },

    "Яблоня": {
        "emoji": "🍏",
        "chairman_role": 1539385115137015948,
        "deputy_role": 1539415956747714680,
        "member_role": 1539413338625413191,
        "hr_role": 1539653354903568394,

        # Роль, которую бот ТЕГАЕТ в заявке
        "ping_role": 1539422372480819211,

        "hr_name": "Начальник Отдела Кадров"
    },

    # ========================================================
    # НОВАЯ ПАРТИЯ
    # ========================================================

    "Развитие России": {
        "emoji": "🇷🇺",
        "chairman_role": 1541065850180730933,
        "deputy_role": 1541066057316438057,
        "member_role": 1541066441241927751,
        "hr_role": 1541066829668294717,

        # Роль, которую нужно ТЕГАТЬ
        "ping_role": 1541066153588424796,

        "hr_name": "Начальник Отдела Кадров"
    }
}

# ============================================================
# ССЫЛКИ НА ПАРТИИ
# ============================================================

PARTY_LINKS = {
    "Единые Люди":
        "https://forum.russia.online/threads/politicheskaya-partiya-yedinyye-lyudi.379/",

    "Старые Люди":
        "https://forum.russia.online/threads/rossiiskaya-demokraticheskaya-partiya-staryye-lyudi.374/#post-3235",

    "Яблоня":
        "https://forum.russia.online/threads/rossiiskaya-demokraticheskaya-partiya-yablonya.373/#post-3231",

    "Развитие России":
        "https://forum.russia.online/threads/partiya-rossiiskoi-federatsii-razvitiye-rossii.1769/"
}

# ============================================================
# INTENTS
# ============================================================

intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.message_content = True

update_lock = asyncio.Lock()
request_lock = asyncio.Lock()

active_requests = {}

# ============================================================
# JSON
# ============================================================

def load_json_id(filepath):
    if not os.path.exists(filepath):
        return None

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        return data.get("message_id")

    except Exception:
        return None


def save_json_id(filepath, message_id):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(
            {"message_id": message_id},
            f,
            ensure_ascii=False,
            indent=4
        )

# ============================================================
# ПРОВЕРКИ РОЛЕЙ
# ============================================================

def is_party_hr(member, party_name):
    party = PARTIES.get(party_name)

    if not party:
        return False

    hr_role = member.guild.get_role(party["hr_role"])
    ping_role = member.guild.get_role(party["ping_role"])

    has_hr = hr_role in member.roles if hr_role else False
    has_ping = ping_role in member.roles if ping_role else False

    return has_hr or has_ping


def get_member_party(member):
    role_ids = {role.id for role in member.roles}

    for party_name, settings in PARTIES.items():

        party_roles = {
            settings["chairman_role"],
            settings["deputy_role"],
            settings["member_role"],
            settings["hr_role"]
        }

        if role_ids.intersection(party_roles):
            return party_name

    return None


def get_manager_party(member):
    role_ids = {role.id for role in member.roles}

    for party_name, settings in PARTIES.items():

        if settings["chairman_role"] in role_ids:
            return party_name

        if settings["deputy_role"] in role_ids:
            return party_name

    return None


def get_highest_party_position(member):
    role_ids = {role.id for role in member.roles}

    candidates = []

    for party_name, settings in PARTIES.items():

        if settings["chairman_role"] in role_ids:
            role = discord.utils.get(
                member.roles,
                id=settings["chairman_role"]
            )

            if role:
                candidates.append(
                    (4, role.position, party_name, "chairman")
                )

        if settings["deputy_role"] in role_ids:
            role = discord.utils.get(
                member.roles,
                id=settings["deputy_role"]
            )

            if role:
                candidates.append(
                    (3, role.position, party_name, "deputy")
                )

        if settings["hr_role"] in role_ids:
            role = discord.utils.get(
                member.roles,
                id=settings["hr_role"]
            )

            if role:
                candidates.append(
                    (2, role.position, party_name, "hr")
                )

        if settings["member_role"] in role_ids:
            role = discord.utils.get(
                member.roles,
                id=settings["member_role"]
            )

            if role:
                candidates.append(
                    (1, role.position, party_name, "member")
                )

    if not candidates:
        return None

    candidates.sort(
        key=lambda x: (x[0], x[1]),
        reverse=True
    )

    return candidates[0]

# ============================================================
# СОСТАВ
# ============================================================

def build_message(guild):

    lines = [
        "## 📋 СОСТАВ ПОЛИТИЧЕСКИХ ПАРТИЙ",
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        ""
    ]

    party_members = {
        party_name: {
            "chairman": [],
            "deputy": [],
            "hr": [],
            "member": []
        }

        for party_name in PARTIES
    }

    for member in guild.members:

        if member.bot:
            continue

        highest = get_highest_party_position(member)

        if highest is None:
            continue

        _, _, party_name, position = highest

        party_members[party_name][position].append(member)

    for party_name, settings in PARTIES.items():

        lines.append(
            f"## {settings['emoji']} Члены партии «{party_name}»\n"
        )

        for member in party_members[party_name]["chairman"]:
            lines.append(
                f"👑 **Председатель** — <@{member.id}>"
            )

        for member in party_members[party_name]["deputy"]:
            lines.append(
                f"🔹 **Зам. Председателя** — <@{member.id}>"
            )

        for member in party_members[party_name]["hr"]:
            lines.append(
                f"📋 **{settings['hr_name']}** — <@{member.id}>"
            )

        for member in party_members[party_name]["member"]:
            lines.append(
                f"👤 **Член партии** — <@{member.id}>"
            )

        if not any(party_members[party_name].values()):
            lines.append(
                "▫️ *Нет участников с соответствующими ролями*"
            )

        lines.append(
            "\n━━━━━━━━━━━━━━━━━━━━\n"
        )

    return "\n".join(lines)


async def update_message():

    async with update_lock:

        guild = bot.get_guild(GUILD_ID)

        if guild is None:
            return

        channel = guild.get_channel(ROSTER_CHANNEL_ID)

        if channel is None:
            return

        content = build_message(guild)

        message_id = load_json_id(MESSAGE_FILE)

        allowed_mentions = discord.AllowedMentions.none()

        if message_id:

            try:

                msg = await channel.fetch_message(message_id)

                await msg.edit(
                    content=content,
                    allowed_mentions=allowed_mentions
                )

                return

            except discord.NotFound:
                pass

            except Exception as e:

                print(
                    f"❌ Ошибка обновления состава: {e}"
                )

                return

        try:

            msg = await channel.send(
                content=content,
                allowed_mentions=allowed_mentions,
                silent=True
            )

            save_json_id(
                MESSAGE_FILE,
                msg.id
            )

        except Exception as e:

            print(
                f"❌ Ошибка отправки состава: {e}"
            )

# ============================================================
# ЗАЯВКИ
# ============================================================

def make_channel_name(member):

    username = "".join(
        char
        for char in member.name.lower()
        if char.isalnum() or char in "-_"
    )

    if not username:
        username = "пользователь"

    return f"заявка-{username}-{str(member.id)[-6:]}"


def get_application_data(channel):

    if not channel.topic:
        return None, None

    parts = channel.topic.split(":")

    if len(parts) < 2:
        return None, None

    if parts[0] != "application":
        return None, None

    applicant_id = (
        int(parts[1])
        if parts[1].isdigit()
        else None
    )

    reviewer_id = (
        int(parts[2])
        if len(parts) >= 3 and parts[2].isdigit()
        else None
    )

    return applicant_id, reviewer_id


def find_existing_application(category, user_id):

    for channel in category.text_channels:

        applicant_id, _ = get_application_data(channel)

        if applicant_id == user_id:
            return channel

    return None

# ============================================================
# EMBED ЗАЯВКИ
# ============================================================

def build_application_embed(
    member,
    party_name,
    name,
    passport,
    age,
    reason,
    reviewer=None
):

    party = PARTIES[party_name]

    embed = discord.Embed(
        title="📋 ЗАЯВКА НА ВСТУПЛЕНИЕ",
        description=(
            f"👤 **Заявитель:** {member.mention}\n\n"

            f"🏛️ **Партия:** "
            f"{party['emoji']} **{party_name}**\n\n"

            "━━━━━━━━━━━━━━━━━━━━\n\n"

            "### 📝 АНКЕТА\n\n"

            f"**Ваше Имя и Фамилия:**\n"
            f"`{name}`\n\n"

            f"**Номер Паспорта:**\n"
            f"`{passport}`\n\n"

            f"**Возраст (ООС):**\n"
            f"`{age}`\n\n"

            f"**Почему Вы выбрали именно эту партию?**\n"
            f"`{reason}`"
        ),

        color=(
            discord.Color.blue()
            if reviewer is None
            else discord.Color.from_rgb(40, 120, 220)
        )
    )

    if reviewer:

        embed.add_field(
            name="📊 Статус",
            value="🔵 **На рассмотрении**",
            inline=False
        )

        embed.add_field(
            name="👤 Рассматривает",
            value=reviewer.mention,
            inline=False
        )

    else:

        embed.add_field(
            name="📊 Статус",
            value="🟡 **Ожидает рассмотрения**",
            inline=False
        )

        embed.add_field(
            name="👤 Рассматривает",
            value="Не назначен",
            inline=False
        )

    embed.set_image(url=EMBED_IMAGE_URL)

    embed.set_footer(
        text="Система вступления в политические партии"
    )

    return embed

# ============================================================
# АРХИВ ЗАЯВОК
# ============================================================

async def archive_application(
    guild,
    applicant,
    party_name,
    name,
    passport,
    age,
    reason,
    reviewer,
    approved,
    decline_reason=None
):

    channel = guild.get_channel(
        APPLICATION_ARCHIVE_CHANNEL_ID
    )

    if channel is None:
        print("❌ Канал архива заявок не найден.")
        return

    party = PARTIES[party_name]

    if approved:

        title = "✅ ЗАЯВКА ПРИНЯТА"
        color = discord.Color.green()
        status = "✅ Принят"

    else:

        title = "❌ ЗАЯВКА ОТКЛОНЕНА"
        color = discord.Color.red()
        status = "❌ Отказано"

    description = (
        f"👤 **Заявитель:** "
        f"{applicant.mention if applicant else 'Не найден'}\n\n"

        f"🏛️ **Партия:** "
        f"{party['emoji']} **{party_name}**\n\n"

        "━━━━━━━━━━━━━━━━━━━━\n\n"

        f"**Имя и Фамилия:**\n"
        f"`{name}`\n\n"

        f"**Номер Паспорта:**\n"
        f"`{passport}`\n\n"

        f"**Возраст (ООС):**\n"
        f"`{age}`\n\n"

        f"**Почему выбрана эта партия:**\n"
        f"`{reason}`\n\n"

        "━━━━━━━━━━━━━━━━━━━━\n\n"

        f"📊 **Статус:** {status}\n\n"

        f"👤 **Рассмотрел:** "
        f"{reviewer.mention if reviewer else 'Неизвестно'}"
    )

    if not approved:

        description += (
            "\n\n"
            "📝 **Причина отказа:**\n"
            f"`{decline_reason}`"
        )

    embed = discord.Embed(
        title=title,
        description=description,
        color=color
    )

    embed.set_image(url=EMBED_IMAGE_URL)

    embed.set_footer(
        text="Архив рассмотренных заявок"
    )

    try:

        await channel.send(
            embed=embed,
            allowed_mentions=discord.AllowedMentions.none()
        )

    except Exception as e:

        print(
            f"❌ Ошибка отправки заявки в архив: {e}"
        )

# ============================================================
# СОЗДАНИЕ ЗАЯВКИ
# ============================================================

async def create_application(
    interaction,
    party_name,
    name,
    passport,
    age,
    reason
):

    guild = interaction.guild
    member = interaction.user
    party = PARTIES[party_name]

    category = guild.get_channel(
        APPLICATION_CATEGORY_ID
    )

    if not isinstance(
        category,
        discord.CategoryChannel
    ):

        await interaction.response.send_message(
            "❌ Категория заявок не найдена.",
            ephemeral=True
        )

        return

    if find_existing_application(
        category,
        member.id
    ):

        await interaction.response.send_message(
            "❌ У вас уже есть открытая заявка.",
            ephemeral=True
        )

        return

    hr_role = guild.get_role(
        party["hr_role"]
    )

    ping_role = guild.get_role(
        party["ping_role"]
    )

    overwrites = {

        guild.default_role:
            discord.PermissionOverwrite(
                view_channel=False
            ),

        member:
            discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True
            )
    }

    if hr_role:

        overwrites[hr_role] = discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            read_message_history=True,
            manage_messages=True
        )

    if ping_role:

        overwrites[ping_role] = discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            read_message_history=True,
            manage_messages=True
        )

    try:

        channel = await guild.create_text_channel(
            name=make_channel_name(member),
            category=category,
            topic=f"application:{member.id}",
            overwrites=overwrites,
            reason=f"Заявка в партию {party_name}"
        )

    except Exception as error:

        await interaction.response.send_message(
            f"❌ Ошибка создания канала: `{error}`",
            ephemeral=True
        )

        return

    await interaction.response.send_message(
        f"✅ **Заявка создана!**\n"
        f"📋 {channel.mention}",
        ephemeral=True
    )

    embed = build_application_embed(
        member,
        party_name,
        name,
        passport,
        age,
        reason
    )

    view = ApplicationView(
        member.id,
        party_name,
        name,
        passport,
        age,
        reason
    )

    # ========================================================
    # СНАЧАЛА ЭМБЕД ЗАЯВКИ
    # ========================================================

    await channel.send(
        embed=embed,
        view=view,
        allowed_mentions=discord.AllowedMentions(
            roles=False,
            users=False,
            everyone=False
        )
    )

    # ========================================================
    # ПОСЛЕ ЭМБЕДА — ПРИВЕТСТВИЕ И ФОРМА НИКА
    # ========================================================

    tag_mention = (
        ping_role.mention
        if ping_role
        else "@here"
    )

    await channel.send(
        content=(
            f"{tag_mention} {member.mention}\n\n"
            "Приветствую, поставьте ник по форме:\n"
            f"**{party_name} | Имя Фамилия**"
        ),
        allowed_mentions=discord.AllowedMentions(
            roles=True,
            users=True,
            everyone=False
        )
    )

# ============================================================
# МОДАЛЬНОЕ ОКНО ВСТУПЛЕНИЯ
# ============================================================

class ApplicationModal(discord.ui.Modal):

    def __init__(self, party_name):

        super().__init__(
            title=f"Вступление — {party_name}"
        )

        self.party_name = party_name

        self.name_input = discord.ui.TextInput(
            label="Ваше Имя и Фамилия",
            placeholder="Например: Иван Иванов",
            required=True,
            min_length=2,
            max_length=100
        )

        self.passport_input = discord.ui.TextInput(
            label="Номер Паспорта",
            placeholder="Введите номер паспорта",
            required=True,
            max_length=100
        )

        self.age_input = discord.ui.TextInput(
            label="Возраст (ООС)",
            placeholder="Введите ваш возраст",
            required=True,
            max_length=3
        )

        self.reason_input = discord.ui.TextInput(
            label="Почему Вы выбрали именно эту партию?",
            placeholder="Напишите причину выбора партии",
            style=discord.TextStyle.paragraph,
            required=True,
            min_length=2,
            max_length=1000
        )

        self.add_item(self.name_input)
        self.add_item(self.passport_input)
        self.add_item(self.age_input)
        self.add_item(self.reason_input)

    async def on_submit(self, interaction):

        await create_application(
            interaction,
            self.party_name,
            str(self.name_input.value),
            str(self.passport_input.value),
            str(self.age_input.value),
            str(self.reason_input.value)
        )

# ============================================================
# ГЛАВНАЯ ПАНЕЛЬ
# ============================================================

class MainPanelView(discord.ui.View):

    def __init__(self):

        super().__init__(timeout=None)

    @discord.ui.button(
        label="Единые Люди",
        emoji="👥",
        style=discord.ButtonStyle.primary,
        custom_id="join_united_people"
    )
    async def united_people(
        self,
        interaction,
        button
    ):

        await interaction.response.send_modal(
            ApplicationModal("Единые Люди")
        )

    @discord.ui.button(
        label="Старые Люди",
        emoji="🧓",
        style=discord.ButtonStyle.secondary,
        custom_id="join_old_people"
    )
    async def old_people(
        self,
        interaction,
        button
    ):

        await interaction.response.send_modal(
            ApplicationModal("Старые Люди")
        )

    @discord.ui.button(
        label="Яблоня",
        emoji="🍏",
        style=discord.ButtonStyle.success,
        custom_id="join_apple"
    )
    async def apple(
        self,
        interaction,
        button
    ):

        await interaction.response.send_modal(
            ApplicationModal("Яблоня")
        )

    @discord.ui.button(
        label="Развитие России",
        emoji="🇷🇺",
        style=discord.ButtonStyle.primary,
        custom_id="join_russia_development"
    )
    async def russia_development(
        self,
        interaction,
        button
    ):

        await interaction.response.send_modal(
            ApplicationModal("Развитие России")
        )

# ============================================================
# ВЫБОР ГОЛОСОВОГО КАНАЛА
# ============================================================

class VoiceChannelSelect(discord.ui.Select):

    def __init__(
        self,
        application_view,
        guild,
        voice_channels
    ):

        self.application_view = application_view
        self.guild = guild

        options = [

            discord.SelectOption(
                label=vc.name[:100],
                value=str(vc.id),
                emoji="🔊"
            )

            for vc in voice_channels[:25]
        ]

        if not options:

            options.append(
                discord.SelectOption(
                    label="Голосовые каналы не найдены",
                    value="none"
                )
            )

        super().__init__(
            placeholder="🔊 Выберите голосовой канал",
            options=options,
            custom_id="choose_interview_voice"
        )

    async def callback(self, interaction):

        await interaction.response.defer(
            ephemeral=True
        )

        if not is_party_hr(
            interaction.user,
            self.application_view.party_name
        ):

            await interaction.followup.send(
                "❌ Только кадровик этой партии может вызвать участника.",
                ephemeral=True
            )

            return

        if self.values[0] == "none":

            await interaction.followup.send(
                "❌ Голосовой канал не найден.",
                ephemeral=True
            )

            return

        voice_channel = interaction.guild.get_channel(
            int(self.values[0])
        )

        if not voice_channel:

            await interaction.followup.send(
                "❌ Голосовой канал больше не существует.",
                ephemeral=True
            )

            return

        applicant = interaction.guild.get_member(
            self.application_view.applicant_id
        )

        if not applicant:

            await interaction.followup.send(
                "❌ Участник не найден на сервере.",
                ephemeral=True
            )

            return

        voice_link = (
            f"https://discord.com/channels/"
            f"{interaction.guild.id}/"
            f"{voice_channel.id}"
        )

        await interaction.channel.send(
            content=(
                f"📞 **ВЫЗОВ НА ОБЗВОН**\n\n"
                f"👤 {applicant.mention}\n\n"
                f"Кадровик {interaction.user.mention} "
                f"вызывает вас на обзвон.\n\n"
                f"🔊 **Голосовой канал:** "
                f"{voice_channel.mention}"
            ),
            allowed_mentions=discord.AllowedMentions(
                users=True
            )
        )

        try:

            await applicant.send(
                f"📞 **ВАС ВЫЗВАЛИ НА ОБЗВОН!**\n\n"
                f"🏛️ Партия: "
                f"**{self.application_view.party_name}**\n"
                f"👤 Кадровик: "
                f"**{interaction.user.display_name}**\n\n"
                f"🔊 **Голосовой канал:**\n"
                f"{voice_link}\n\n"
                f"Перейдите по ссылке для подключения."
            )

            dm_status = (
                "✅ Ссылка отправлена участнику в ЛС."
            )

        except Exception:

            dm_status = (
                "⚠️ Не удалось отправить ЛС "
                "(закрыты сообщения)."
            )

        await interaction.followup.send(
            f"✅ **Участник вызван на обзвон.**\n"
            f"👤 {applicant.mention}\n"
            f"🔊 {voice_channel.mention}\n\n"
            f"{dm_status}",
            ephemeral=True
        )


class VoiceChannelView(discord.ui.View):

    def __init__(
        self,
        application_view,
        guild
    ):

        super().__init__(timeout=60)

        voice_channels = list(
            guild.voice_channels
        )

        voice_channels.sort(
            key=lambda ch: (
                ch.category.position
                if ch.category
                else 999,
                ch.position,
                ch.name.lower()
            )
        )

        self.add_item(
            VoiceChannelSelect(
                application_view,
                guild,
                voice_channels
            )
        )

# ============================================================
# ЗАЯВКА
# ============================================================

class ApplicationView(discord.ui.View):

    def __init__(
        self,
        applicant_id,
        party_name,
        name,
        passport,
        age,
        reason
    ):

        super().__init__(timeout=None)

        self.applicant_id = applicant_id
        self.party_name = party_name
        self.name = name
        self.passport = passport
        self.age = age
        self.reason = reason

# ------------------------------------------------------------
# ВЗЯТЬ НА РАССМОТРЕНИЕ
# ------------------------------------------------------------

    @discord.ui.button(
        label="Взять на рассмотрение",
        emoji="🔎",
        style=discord.ButtonStyle.primary,
        custom_id="app_take"
    )
    async def take_application(
        self,
        interaction,
        button
    ):

        await interaction.response.defer()

        if not is_party_hr(
            interaction.user,
            self.party_name
        ):

            await interaction.followup.send(
                "❌ Только кадровик этой партии может взять заявку.",
                ephemeral=True
            )

            return

        _, reviewer_id = get_application_data(
            interaction.channel
        )

        if reviewer_id is not None:

            await interaction.followup.send(
                "❌ Заявка уже на рассмотрении.",
                ephemeral=True
            )

            return

        await interaction.channel.edit(
            topic=(
                f"application:"
                f"{self.applicant_id}:"
                f"{interaction.user.id}"
            ),
            reason="Заявка взята на рассмотрение"
        )

        if interaction.message.embeds:

            embed = interaction.message.embeds[0]

            embed.color = discord.Color.from_rgb(
                40,
                120,
                220
            )

            embed.clear_fields()

            embed.add_field(
                name="📊 Статус",
                value="🔵 **На рассмотрении**",
                inline=False
            )

            embed.add_field(
                name="👤 Рассматривает",
                value=interaction.user.mention,
                inline=False
            )

            button.disabled = True
            button.label = "На рассмотрении"

            await interaction.message.edit(
                embed=embed,
                view=self
            )

        await interaction.followup.send(
            "✅ Заявка взята вами на рассмотрение.",
            ephemeral=True
        )

# ------------------------------------------------------------
# ОДОБРИТЬ
# ------------------------------------------------------------

    @discord.ui.button(
        label="Одобрить",
        emoji="✅",
        style=discord.ButtonStyle.success,
        custom_id="app_approve"
    )
    async def approve(
        self,
        interaction,
        button
    ):

        await interaction.response.defer()

        if not is_party_hr(
            interaction.user,
            self.party_name
        ):

            await interaction.followup.send(
                "❌ Только кадровик этой партии может одобрить заявку.",
                ephemeral=True
            )

            return

        _, reviewer_id = get_application_data(
            interaction.channel
        )

        if (
            reviewer_id is not None
            and reviewer_id != interaction.user.id
        ):

            await interaction.followup.send(
                "❌ Заявку рассматривает другой кадровик.",
                ephemeral=True
            )

            return

        applicant = interaction.guild.get_member(
            self.applicant_id
        )

        if not applicant:

            await interaction.followup.send(
                "❌ Заявитель не найден на сервере.",
                ephemeral=True
            )

            return

        party = PARTIES[self.party_name]

        member_role = interaction.guild.get_role(
            party["member_role"]
        )

        if not member_role:

            await interaction.followup.send(
                "❌ Роль «Член партии» не найдена.",
                ephemeral=True
            )

            return

        old_roles = []

        for settings in PARTIES.values():

            for role_key in (
                "chairman_role",
                "deputy_role",
                "member_role",
                "hr_role"
            ):

                role = interaction.guild.get_role(
                    settings[role_key]
                )

                if role and role in applicant.roles:
                    old_roles.append(role)

        try:

            if old_roles:

                await applicant.remove_roles(
                    *old_roles,
                    reason="Вступление в партию"
                )

            roles_to_add = [
                member_role
            ]

            if COMMON_PARTY_ROLE_ID:

                common_role = interaction.guild.get_role(
                    COMMON_PARTY_ROLE_ID
                )

                if (
                    common_role
                    and common_role not in applicant.roles
                ):

                    roles_to_add.append(
                        common_role
                    )

            await applicant.add_roles(
                *roles_to_add,
                reason=f"Вступление в партию {self.party_name}"
            )

        except discord.Forbidden:

            await interaction.followup.send(
                "❌ Ошибка прав: переместите роль бота выше ролей партий.",
                ephemeral=True
            )

            return

        # ====================================================
        # АРХИВ
        # ====================================================

        await archive_application(
            interaction.guild,
            applicant,
            self.party_name,
            self.name,
            self.passport,
            self.age,
            self.reason,
            interaction.user,
            True
        )

        embed = discord.Embed(
            title="✅ ЗАЯВКА ОДОБРЕНА",
            description=(
                f"👤 **Заявитель:** {applicant.mention}\n\n"
                f"🏛️ **Партия:** "
                f"{party['emoji']} **{self.party_name}**\n\n"
                f"👤 **Кадровик:** "
                f"{interaction.user.mention}"
            ),
            color=discord.Color.green()
        )

        embed.set_image(
            url=EMBED_IMAGE_URL
        )

        await interaction.message.edit(
            embed=embed,
            view=None
        )

        try:

            await applicant.send(
                f"✅ **ВАША ЗАЯВКА ОДОБРЕНА!**\n"
                f"Вы приняты в партию "
                f"**{self.party_name}**."
            )

        except Exception:
            pass

        await update_message()

        await interaction.channel.send(
            "🔒 Заявка одобрена. Канал будет удалён через 5 секунд."
        )

        await asyncio.sleep(5)

        try:

            await interaction.channel.delete(
                reason="Заявка одобрена"
            )

        except Exception:
            pass

# ------------------------------------------------------------
# ОТКАЗ
# ------------------------------------------------------------

    @discord.ui.button(
        label="Отказать",
        emoji="❌",
        style=discord.ButtonStyle.danger,
        custom_id="app_decline"
    )
    async def decline(
        self,
        interaction,
        button
    ):

        if not is_party_hr(
            interaction.user,
            self.party_name
        ):

            await interaction.response.send_message(
                "❌ Только кадровик этой партии может отказать.",
                ephemeral=True
            )

            return

        _, reviewer_id = get_application_data(
            interaction.channel
        )

        if (
            reviewer_id is not None
            and reviewer_id != interaction.user.id
        ):

            await interaction.response.send_message(
                "❌ Заявку рассматривает другой кадровик.",
                ephemeral=True
            )

            return

        await interaction.response.send_modal(
            AppDeclineModal(
                self.applicant_id,
                self.party_name,
                self.name,
                self.passport,
                self.age,
                self.reason,
                interaction.user.id
            )
        )

# ------------------------------------------------------------
# ОБЗВОН
# ------------------------------------------------------------

    @discord.ui.button(
        label="Вызвать на обзвон",
        emoji="📞",
        style=discord.ButtonStyle.secondary,
        custom_id="app_call"
    )
    async def call_interview(
        self,
        interaction,
        button
    ):

        if not is_party_hr(
            interaction.user,
            self.party_name
        ):

            await interaction.response.send_message(
                "❌ Только кадровик этой партии может вызвать участника.",
                ephemeral=True
            )

            return

        if not interaction.guild.voice_channels:

            await interaction.response.send_message(
                "❌ На сервере нет голосовых каналов.",
                ephemeral=True
            )

            return

        view = VoiceChannelView(
            self,
            interaction.guild
        )

        await interaction.response.send_message(
            "📞 **ВЫЗОВ НА ОБЗВОН**\n\n"
            "Выберите голосовой канал:",
            view=view,
            ephemeral=True
        )

# ============================================================
# МОДАЛЬНОЕ ОКНО ОТКАЗА
# ============================================================

class AppDeclineModal(discord.ui.Modal):

    def __init__(
        self,
        applicant_id,
        party_name,
        name,
        passport,
        age,
        reason,
        reviewer_id
    ):

        super().__init__(
            title="Отказ в принятии"
        )

        self.applicant_id = applicant_id
        self.party_name = party_name
        self.name = name
        self.passport = passport
        self.age = age
        self.application_reason = reason
        self.reviewer_id = reviewer_id

        self.reason = discord.ui.TextInput(
            label="Причина отказа",
            style=discord.TextStyle.paragraph,
            required=True,
            max_length=1000
        )

        self.add_item(self.reason)

    async def on_submit(self, interaction):

        await interaction.response.defer()

        applicant = interaction.guild.get_member(
            self.applicant_id
        )

        decline_reason = str(
            self.reason.value
        ).strip()

        # ====================================================
        # АРХИВ
        # ====================================================

        await archive_application(
            interaction.guild,
            applicant,
            self.party_name,
            self.name,
            self.passport,
            self.age,
            self.application_reason,
            interaction.user,
            False,
            decline_reason
        )

        if applicant:

            try:

                await applicant.send(
                    f"❌ **ВАША ЗАЯВКА ОТКЛОНЕНА**\n\n"
                    f"Партия: **{self.party_name}**\n\n"
                    f"📝 **Причина:**\n"
                    f"{decline_reason}"
                )

            except Exception:
                pass

        await interaction.channel.send(
            "🔒 Заявка отклонена. Канал будет удалён через 5 секунд."
        )

        await asyncio.sleep(5)

        try:

            await interaction.channel.delete(
                reason="Заявка отклонена"
            )

        except Exception:
            pass

# ============================================================
# ПЕРЕВОДЫ
# ============================================================

class RejectReasonModal(discord.ui.Modal):

    def __init__(self, user_id):

        super().__init__(
            title="Причина отказа"
        )

        self.user_id = user_id

        self.reason = discord.ui.TextInput(
            label="Укажите причину отказа",
            placeholder=(
                "Например: руководство партии "
                "не согласно с переводом"
            ),
            style=discord.TextStyle.paragraph,
            required=True,
            min_length=2,
            max_length=1000
        )

        self.add_item(self.reason)

    async def on_submit(self, interaction):

        await reject_request(
            interaction,
            self.user_id,
            self.reason.value.strip()
        )


class PartySelectView(discord.ui.View):

    def __init__(
        self,
        user_id,
        current_party
    ):

        super().__init__(timeout=120)

        self.user_id = user_id
        self.current_party = current_party

        for party_name, settings in PARTIES.items():

            if party_name == current_party:
                continue

            btn = discord.ui.Button(
                label=party_name,
                emoji=settings["emoji"],
                style=discord.ButtonStyle.secondary
            )

            btn.callback = self.make_callback(
                party_name
            )

            self.add_item(btn)

    def make_callback(self, target_party):

        async def callback(interaction):

            if interaction.user.id != self.user_id:

                await interaction.response.send_message(
                    "❌ Это меню предназначено не для вас.",
                    ephemeral=True
                )

                return

            member = interaction.guild.get_member(
                self.user_id
            )

            if member is None:

                await interaction.response.send_message(
                    "❌ Пользователь не найден.",
                    ephemeral=True
                )

                return

            current_party = get_member_party(
                member
            )

            if current_party is None:

                await interaction.response.send_message(
                    "❌ У вас больше нет роли партии.",
                    ephemeral=True
                )

                return

            if current_party == target_party:

                await interaction.response.send_message(
                    "❌ Вы уже состоите в этой партии.",
                    ephemeral=True
                )

                return

            if member.id in active_requests:

                await interaction.response.send_message(
                    "⚠️ У вас уже есть активная заявка на перевод.",
                    ephemeral=True
                )

                return

            await create_transfer_request(
                interaction,
                member,
                current_party,
                target_party
            )

        return callback


class TransferPanel(discord.ui.View):

    def __init__(self):

        super().__init__(timeout=None)

    @discord.ui.button(
        label="Перевестись в другую партию",
        emoji="🔄",
        style=discord.ButtonStyle.primary,
        custom_id="party_transfer_button"
    )
    async def transfer_button(
        self,
        interaction,
        button
    ):

        if (
            interaction.guild is None
            or interaction.guild.id != GUILD_ID
        ):

            await interaction.response.send_message(
                "❌ Этот бот здесь не работает.",
                ephemeral=True
            )

            return

        member = interaction.guild.get_member(
            interaction.user.id
        )

        if member is None:
            return

        current_party = get_member_party(
            member
        )

        if current_party is None:

            await interaction.response.send_message(
                "❌ У вас нет роли политической партии.",
                ephemeral=True
            )

            return

        if member.id in active_requests:

            await interaction.response.send_message(
                "⚠️ У вас уже есть активная заявка на перевод.",
                ephemeral=True
            )

            return

        settings = PARTIES[current_party]

        view = PartySelectView(
            member.id,
            current_party
        )

        await interaction.response.send_message(
            f"🔄 **Перевод между партиями**\n\n"
            f"Ваша текущая партия:\n"
            f"{settings['emoji']} **{current_party}**\n\n"
            f"Выберите партию для перехода:",
            view=view,
            ephemeral=True
        )


class ApprovalView(discord.ui.View):

    def __init__(self, user_id):

        super().__init__(timeout=None)

        self.user_id = user_id

    @discord.ui.button(
        label="Одобрить",
        emoji="✅",
        style=discord.ButtonStyle.success,
        custom_id="transfer_approve_button"
    )
    async def approve(
        self,
        interaction,
        button
    ):

        await approve_request(
            interaction,
            self.user_id
        )

    @discord.ui.button(
        label="Отклонить",
        emoji="❌",
        style=discord.ButtonStyle.danger,
        custom_id="transfer_reject_button"
    )
    async def reject(
        self,
        interaction,
        button
    ):

        manager_party = get_manager_party(
            interaction.user
        )

        if manager_party is None:

            await interaction.response.send_message(
                "❌ Только руководство партий может отклонять заявки.",
                ephemeral=True
            )

            return

        request = active_requests.get(
            self.user_id
        )

        if request is None:

            await interaction.response.send_message(
                "❌ Эта заявка уже закрыта.",
                ephemeral=True
            )

            return

        if manager_party not in [
            request["from_party"],
            request["to_party"]
        ]:

            await interaction.response.send_message(
                "❌ Вы не относитесь к партиям этой заявки.",
                ephemeral=True
            )

            return

        await interaction.response.send_modal(
            RejectReasonModal(
                self.user_id
            )
        )

# ============================================================
# СОЗДАНИЕ ПЕРЕВОДА
# ============================================================

async def create_transfer_request(
    interaction,
    member,
    from_party,
    to_party
):

    async with request_lock:

        if member.id in active_requests:

            await interaction.response.send_message(
                "⚠️ У вас уже есть активная заявка.",
                ephemeral=True
            )

            return

        channel = interaction.guild.get_channel(
            TRANSFER_CHANNEL_ID
        )

        if channel is None:

            await interaction.response.send_message(
                "❌ Канал переводов не найден.",
                ephemeral=True
            )

            return

        active_requests[member.id] = {

            "message_id": None,

            "from_party": from_party,

            "to_party": to_party,

            "from_approved": False,

            "to_approved": False
        }

        old_settings = PARTIES[from_party]
        new_settings = PARTIES[to_party]

        roles = [

            interaction.guild.get_role(
                old_settings["chairman_role"]
            ),

            interaction.guild.get_role(
                old_settings["deputy_role"]
            ),

            interaction.guild.get_role(
                new_settings["chairman_role"]
            ),

            interaction.guild.get_role(
                new_settings["deputy_role"]
            )
        ]

        mentions = [
            role.mention
            for role in roles
            if role is not None
        ]

        embed = discord.Embed(
            title="🔄 Заявка на перевод между партиями",

            description=(
                f"👤 **Заявитель:** "
                f"{member.mention}\n\n"

                f"🏛️ **Текущая партия:**\n"
                f"{old_settings['emoji']} "
                f"**{from_party}**\n\n"

                f"➡️ **Новая партия:**\n"
                f"{new_settings['emoji']} "
                f"**{to_party}**\n\n"

                "━━━━━━━━━━━━━━━━━━━━\n\n"

                "Для завершения перевода необходимо "
                "**одобрение руководства обеих партий**."
            ),

            color=discord.Color.blurple()
        )

        embed.add_field(
            name=f"🏛️ {from_party}",
            value="⏳ Ожидается одобрение",
            inline=True
        )

        embed.add_field(
            name=f"🏛️ {to_party}",
            value="⏳ Ожидается одобрение",
            inline=True
        )

        embed.set_footer(
            text="Система переводов между партиями"
        )

        message = await channel.send(
            content=" ".join(mentions),

            embed=embed,

            view=ApprovalView(
                member.id
            ),

            allowed_mentions=discord.AllowedMentions(
                roles=True,
                users=False,
                everyone=False
            )
        )

        active_requests[
            member.id
        ]["message_id"] = message.id

        await interaction.response.send_message(
            f"✅ **Заявка отправлена!**\n"
            f"Вы подали заявку на перевод из "
            f"**{from_party}** в **{to_party}**.",
            ephemeral=True
        )

# ============================================================
# ОДОБРЕНИЕ ПЕРЕВОДА
# ============================================================

async def approve_request(
    interaction,
    user_id
):

    async with request_lock:

        request = active_requests.get(
            user_id
        )

        if request is None:

            await interaction.response.send_message(
                "❌ Эта заявка уже закрыта.",
                ephemeral=True
            )

            return

        manager_party = get_manager_party(
            interaction.user
        )

        if manager_party is None:

            await interaction.response.send_message(
                "❌ Только руководство партии может одобрять заявки.",
                ephemeral=True
            )

            return

        if manager_party == request["from_party"]:

            if request["from_approved"]:

                await interaction.response.send_message(
                    "⚠️ Ваша партия уже одобрила заявку.",
                    ephemeral=True
                )

                return

            request["from_approved"] = True

        elif manager_party == request["to_party"]:

            if request["to_approved"]:

                await interaction.response.send_message(
                    "⚠️ Ваша партия уже одобрила заявку.",
                    ephemeral=True
                )

                return

            request["to_approved"] = True

        else:

            await interaction.response.send_message(
                "❌ Вы не относитесь к партиям этой заявки.",
                ephemeral=True
            )

            return

        if (
            request["from_approved"]
            and request["to_approved"]
        ):

            member = interaction.guild.get_member(
                user_id
            )

            if member is None:

                await interaction.response.send_message(
                    "❌ Пользователь не найден.",
                    ephemeral=True
                )

                return

            await complete_transfer(
                interaction,
                member,
                request
            )

            return

        await interaction.response.send_message(
            "✅ Ваше одобрение принято. "
            "Ожидается решение второй стороны.",
            ephemeral=True
        )

        await update_request_message(
            interaction.guild,
            request,
            user_id
        )

# ============================================================
# ОТКАЗ В ПЕРЕВОДЕ
# ============================================================

async def reject_request(
    interaction,
    user_id,
    reason
):

    async with request_lock:

        request = active_requests.get(
            user_id
        )

        if request is None:

            await interaction.response.send_message(
                "❌ Эта заявка уже закрыта.",
                ephemeral=True
            )

            return

        member = interaction.guild.get_member(
            user_id
        )

        channel = interaction.guild.get_channel(
            TRANSFER_CHANNEL_ID
        )

        if channel is not None:

            try:

                message = await channel.fetch_message(
                    request["message_id"]
                )

                applicant_text = (
                    member.mention
                    if member
                    else f"<@{user_id}>"
                )

                embed = discord.Embed(
                    title="❌ Перевод отклонён",

                    description=(
                        f"👤 **Заявитель:** "
                        f"{applicant_text}\n\n"

                        f"🏛️ **Из:** "
                        f"{request['from_party']}\n"

                        f"➡️ **В:** "
                        f"{request['to_party']}\n\n"

                        f"👤 **Отклонил:** "
                        f"{interaction.user.mention}\n\n"

                        "━━━━━━━━━━━━━━━━━━━━\n\n"

                        f"📝 **Причина:**\n"
                        f"{reason}"
                    ),

                    color=discord.Color.red()
                )

                await message.edit(
                    content="❌ **ЗАЯВКА ОТКЛОНЕНА**",
                    embed=embed,
                    view=None
                )

            except Exception:
                pass

        if member is not None:

            try:

                await member.send(
                    f"❌ **Ваш перевод отклонён**\n\n"
                    f"Из: **{request['from_party']}**\n"
                    f"В: **{request['to_party']}**\n\n"
                    f"📝 **Причина:**\n"
                    f"{reason}"
                )

            except Exception:
                pass

        del active_requests[user_id]

        await interaction.response.send_message(
            "❌ **Заявка отклонена.**",
            ephemeral=True
        )

# ============================================================
# ЗАВЕРШЕНИЕ ПЕРЕВОДА
# ============================================================

async def complete_transfer(
    interaction,
    member,
    request
):

    from_party = request["from_party"]
    to_party = request["to_party"]

    old_settings = PARTIES[from_party]
    new_settings = PARTIES[to_party]

    old_roles = []

    for role_key in (
        "member_role",
        "chairman_role",
        "deputy_role",
        "hr_role"
    ):

        role = interaction.guild.get_role(
            old_settings[role_key]
        )

        if role and role in member.roles:
            old_roles.append(role)

    new_member_role = interaction.guild.get_role(
        new_settings["member_role"]
    )

    try:

        if old_roles:

            await member.remove_roles(
                *old_roles,
                reason="Перевод между партиями"
            )

        if new_member_role is not None:

            await member.add_roles(
                new_member_role,
                reason="Перевод между партиями"
            )

    except discord.Forbidden:

        await interaction.response.send_message(
            "❌ Не удалось изменить роли. "
            "Проверьте права бота.",
            ephemeral=True
        )

        return

    channel = interaction.guild.get_channel(
        TRANSFER_CHANNEL_ID
    )

    if channel is not None:

        try:

            message = await channel.fetch_message(
                request["message_id"]
            )

            embed = discord.Embed(
                title="✅ Перевод успешно завершён",

                description=(
                    f"👤 **Заявитель:** "
                    f"{member.mention}\n\n"

                    f"🏛️ **Старая партия:** "
                    f"{old_settings['emoji']} "
                    f"**{from_party}**\n\n"

                    f"➡️ **Новая партия:** "
                    f"{new_settings['emoji']} "
                    f"**{to_party}**\n\n"

                    "━━━━━━━━━━━━━━━━━━━━\n\n"

                    "✅ Обе стороны одобрили перевод. "
                    "Роли изменены автоматически."
                ),

                color=discord.Color.green()
            )

            await message.edit(
                content="✅ **ПЕРЕВОД ЗАВЕРШЁН**",
                embed=embed,
                view=None
            )

        except Exception:
            pass

    try:

        await member.send(
            f"✅ **Ваш перевод одобрен!**\n\n"
            f"Вы переведены из **{from_party}** "
            f"в **{to_party}**."
        )

    except Exception:
        pass

    del active_requests[
        member.id
    ]

    await interaction.response.send_message(
        f"🎉 **Перевод завершён!**\n"
        f"Пользователь переведён в **{to_party}**.",
        ephemeral=True
    )

    await update_message()

# ============================================================
# ОБНОВЛЕНИЕ ЗАЯВКИ НА ПЕРЕВОД
# ============================================================

async def update_request_message(
    guild,
    request,
    user_id
):

    channel = guild.get_channel(
        TRANSFER_CHANNEL_ID
    )

    if channel is None:
        return

    try:

        message = await channel.fetch_message(
            request["message_id"]
        )

        member = guild.get_member(
            user_id
        )

        embed = discord.Embed(
            title="🔄 Заявка на перевод",

            description=(
                f"👤 **Заявитель:** "
                f"{member.mention if member else f'<@{user_id}>'}\n\n"

                f"🏛️ **Из:** "
                f"{request['from_party']}\n"

                f"➡️ **В:** "
                f"{request['to_party']}\n\n"

                "━━━━━━━━━━━━━━━━━━━━\n\n"

                "Для завершения перевода "
                "необходимо одобрение обеих сторон."
            ),

            color=discord.Color.orange()
        )

        embed.add_field(
            name=f"🏛️ {request['from_party']}",
            value=(
                "✅ Одобрено"
                if request["from_approved"]
                else "⏳ Ожидается"
            ),
            inline=True
        )

        embed.add_field(
            name=f"🏛️ {request['to_party']}",
            value=(
                "✅ Одобрено"
                if request["to_approved"]
                else "⏳ Ожидается"
            ),
            inline=True
        )

        await message.edit(
            embed=embed
        )

    except Exception:
        pass

# ============================================================
# ПАНЕЛЬ ПЕРЕВОДОВ
# ============================================================

async def create_transfer_panel(guild):

    channel = guild.get_channel(
        TRANSFER_CHANNEL_ID
    )

    if channel is None:
        return

    panel_id = load_json_id(
        PANEL_FILE
    )

    if panel_id:

        try:

            msg = await channel.fetch_message(
                panel_id
            )

            await msg.edit(
                view=TransferPanel()
            )

            return

        except discord.NotFound:
            pass

    embed = discord.Embed(
        title="🔄 Перевод между партиями",

        description=(
            "Хотите перейти в другую политическую партию?\n\n"

            "Нажмите кнопку ниже и выберите партию, "
            "в которую хотите перевестись.\n\n"

            "━━━━━━━━━━━━━━━━━━━━\n\n"

            "📋 **Как проходит перевод:**\n\n"

            "1️⃣ Нажмите кнопку перевода\n"
            "2️⃣ Выберите желаемую партию\n"
            "3️⃣ Руководство обеих партий рассмотрит заявку\n"
            "4️⃣ Роли будут выданы автоматически"
        ),

        color=discord.Color.blurple()
    )

    embed.set_footer(
        text="Система переводов между партиями"
    )

    msg = await channel.send(
        embed=embed,
        view=TransferPanel(),
        silent=True
    )

    save_json_id(
        PANEL_FILE,
        msg.id
    )

# ============================================================
# ПАНЕЛЬ ВСТУПЛЕНИЯ
# ============================================================

async def create_join_panel(guild):

    channel = guild.get_channel(
        JOIN_CHANNEL_ID
    )

    if (
        channel is None
        or not isinstance(channel, discord.TextChannel)
    ):
        return

    embed = discord.Embed(
        title="🏛️ ПОЛИТИЧЕСКИЕ ПАРТИИ",

        description=(
            "### Добро пожаловать!\n\n"

            "Здесь вы можете ознакомиться "
            "с политическими партиями и подать "
            "заявление на вступление.\n\n"

            "Перед подачей заявления рекомендуем "
            "ознакомиться с выбранной партией.\n\n"

            "━━━━━━━━━━━━━━━━━━━━"
        ),

        color=discord.Color.from_rgb(
            40,
            70,
            120
        )
    )

    for p_name, p_link in PARTY_LINKS.items():

        embed.add_field(
            name=(
                f"{PARTIES[p_name]['emoji']}  "
                f"{p_name.upper()}"
            ),

            value=(
                f"Партия «{p_name}».\n"
                f"[📖 Ознакомиться с партией]({p_link})"
            ),

            inline=False
        )

    embed.set_image(
        url=EMBED_IMAGE_URL
    )

    embed.set_footer(
        text="Выберите партию ниже, чтобы подать заявление"
    )

    panel_id = load_json_id(
        JOIN_PANEL_FILE
    )

    if panel_id:

        try:

            msg = await channel.fetch_message(
                panel_id
            )

            await msg.edit(
                embed=embed,
                view=MainPanelView()
            )

            return

        except discord.NotFound:
            pass

    msg = await channel.send(
        embed=embed,
        view=MainPanelView()
    )

    save_json_id(
        JOIN_PANEL_FILE,
        msg.id
    )

# ============================================================
# БОТ
# ============================================================

class UnifiedPartyBot(commands.Bot):

    def __init__(self):

        super().__init__(
            command_prefix="!",
            intents=intents
        )

    async def setup_hook(self):

        self.add_view(
            TransferPanel()
        )

        self.add_view(
            MainPanelView()
        )


bot = UnifiedPartyBot()

# ============================================================
# READY
# ============================================================

@bot.event
async def on_ready():

    print(
        f"🤖 БОТ ЗАПУЩЕН: {bot.user}"
    )

    guild = bot.get_guild(
        GUILD_ID
    )

    if guild is None:

        print(
            f"❌ Сервер ID {GUILD_ID} не найден!"
        )

        return

    print(
        f"✅ Сервер: {guild.name}"
    )

    await update_message()

    await create_transfer_panel(
        guild
    )

    await create_join_panel(
        guild
    )

    print(
        "🟢 Все системы готовы к работе."
    )

# ============================================================
# СОБЫТИЯ УЧАСТНИКОВ
# ============================================================

@bot.event
async def on_member_join(member):

    if member.guild.id == GUILD_ID:

        await update_message()


@bot.event
async def on_member_remove(member):

    if member.guild.id == GUILD_ID:

        await update_message()


@bot.event
async def on_member_update(
    before,
    after
):

    if (
        after.guild.id == GUILD_ID
        and {
            r.id for r in before.roles
        } != {
            r.id for r in after.roles
        }
    ):

        await update_message()

# ============================================================
# ЗАПУСК
# ============================================================

if __name__ == "__main__":

    bot.run(TOKEN)