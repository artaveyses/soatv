import discord
import os
import json
import asyncio
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

# =========================================================
# НАСТРОЙКИ
# =========================================================

GUILD_ID = 1539367774432923689

# Канал состава
CHANNEL_ID = 1539426933433958431

# Канал переводов
TRANSFER_CHANNEL_ID = 1539687471854522438

MESSAGE_FILE = "message_id.json"
PANEL_FILE = "transfer_panel.json"


# =========================================================
# ПАРТИИ И РОЛИ
# =========================================================

PARTIES = {

    "Единые Люди": {
        "emoji": "👥",
        "chairman_role": 1539368046790180914,
        "deputy_role": 1539368112913383444,
        "member_role": 1539368577243553854,

        # Начальник Отдела Кадров
        "hr_role": 1539377893283725332,
        "hr_name": "Начальник Отдела Кадров"
    },

    "Старые Люди": {
        "emoji": "🧓",
        "chairman_role": 1539369993622523959,
        "deputy_role": 1539415975391264848,
        "member_role": 1539414044954595348,

        # Начальник отдела кадров
        "hr_role": 1539662127344914512,
        "hr_name": "Начальник отдела кадров"
    },

    "Яблоня": {
        "emoji": "🍏",
        "chairman_role": 1539385115137015948,
        "deputy_role": 1539415956747714680,
        "member_role": 1539413338625413191,

        # Начальник Отдела Кадров
        "hr_role": 1539653354903568394,
        "hr_name": "Начальник Отдела Кадров"
    }
}


# =========================================================
# INTENTS
# =========================================================

intents = discord.Intents.default()
intents.guilds = True
intents.members = True

bot = discord.Client(intents=intents)

update_lock = asyncio.Lock()
request_lock = asyncio.Lock()

active_requests = {}


# =========================================================
# ФАЙЛЫ
# =========================================================

def load_message_id():

    if not os.path.exists(MESSAGE_FILE):
        return None

    try:
        with open(MESSAGE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        return data.get("message_id")

    except Exception:
        return None


def save_message_id(message_id):

    with open(MESSAGE_FILE, "w", encoding="utf-8") as f:

        json.dump(
            {"message_id": message_id},
            f,
            ensure_ascii=False,
            indent=4
        )


def load_panel_id():

    if not os.path.exists(PANEL_FILE):
        return None

    try:
        with open(PANEL_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        return data.get("message_id")

    except Exception:
        return None


def save_panel_id(message_id):

    with open(PANEL_FILE, "w", encoding="utf-8") as f:

        json.dump(
            {"message_id": message_id},
            f,
            ensure_ascii=False,
            indent=4
        )


# =========================================================
# ОПРЕДЕЛЕНИЕ ПАРТИИ
# =========================================================

def get_member_party(member):

    role_ids = {role.id for role in member.roles}

    for party_name, settings in PARTIES.items():

        if settings["chairman_role"] in role_ids:
            return party_name

        if settings["deputy_role"] in role_ids:
            return party_name

        if settings["member_role"] in role_ids:
            return party_name

        if settings["hr_role"] in role_ids:
            return party_name

    return None


# =========================================================
# ОПРЕДЕЛЕНИЕ РУКОВОДСТВА
# =========================================================

def get_manager_party(member):

    role_ids = {role.id for role in member.roles}

    for party_name, settings in PARTIES.items():

        if settings["chairman_role"] in role_ids:
            return party_name

        if settings["deputy_role"] in role_ids:
            return party_name

    return None


# =========================================================
# СОСТАВ ПАРТИЙ
# =========================================================

def build_message(guild):

    lines = []

    lines.append("## 📋 СОСТАВ ПОЛИТИЧЕСКИХ ПАРТИЙ")
    lines.append("")
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("")

    for party_name, settings in PARTIES.items():

        lines.append(
            f"## {settings['emoji']} Члены партии «{party_name}»"
        )

        lines.append("")

        # =================================================
        # ПРЕДСЕДАТЕЛЬ
        # =================================================

        chairman = []

        for member in guild.members:

            if member.bot:
                continue

            role_ids = {role.id for role in member.roles}

            if settings["chairman_role"] in role_ids:
                chairman.append(member)

        for member in chairman:

            lines.append(
                f"👑 **Председатель** — <@{member.id}>"
            )

        # =================================================
        # ЗАМЕСТИТЕЛИ
        # =================================================

        deputies = []

        for member in guild.members:

            if member.bot:
                continue

            role_ids = {role.id for role in member.roles}

            if settings["deputy_role"] in role_ids:
                deputies.append(member)

        for member in deputies:

            lines.append(
                f"🔹 **Зам. Председателя** — <@{member.id}>"
            )

        # =================================================
        # НАЧАЛЬНИК ОТДЕЛА КАДРОВ
        # =================================================

        hr_members = []

        for member in guild.members:

            if member.bot:
                continue

            role_ids = {role.id for role in member.roles}

            if settings["hr_role"] in role_ids:
                hr_members.append(member)

        for member in hr_members:

            lines.append(
                f"📋 **{settings['hr_name']}** — <@{member.id}>"
            )

        # =================================================
        # ОБЫЧНЫЕ УЧАСТНИКИ
        # =================================================

        members = []

        for member in guild.members:

            if member.bot:
                continue

            role_ids = {role.id for role in member.roles}

            # Председатель не показывается как обычный член
            if settings["chairman_role"] in role_ids:
                continue

            # Зам. председателя не показывается как обычный член
            if settings["deputy_role"] in role_ids:
                continue

            # Начальник отдела кадров не показывается
            # дополнительно как обычный член
            if settings["hr_role"] in role_ids:
                continue

            if settings["member_role"] in role_ids:
                members.append(member)

        for member in members:

            lines.append(
                f"👤 **Член партии** — <@{member.id}>"
            )

        # =================================================
        # ЕСЛИ НИКОГО НЕТ
        # =================================================

        if (
            not chairman
            and
            not deputies
            and
            not hr_members
            and
            not members
        ):

            lines.append(
                "▫️ *Нет участников с соответствующими ролями*"
            )

        lines.append("")
        lines.append("━━━━━━━━━━━━━━━━━━━━")
        lines.append("")

    return "\n".join(lines)


# =========================================================
# ОБНОВЛЕНИЕ СОСТАВА
# =========================================================

async def update_message():

    async with update_lock:

        guild = bot.get_guild(GUILD_ID)

        if guild is None:
            print("❌ Сервер не найден.")
            return

        channel = guild.get_channel(CHANNEL_ID)

        if channel is None:
            print("❌ Канал состава не найден.")
            return

        content = build_message(guild)

        message_id = load_message_id()

        allowed_mentions = discord.AllowedMentions.none()

        if message_id:

            try:

                message = await channel.fetch_message(message_id)

                await message.edit(
                    content=content,
                    allowed_mentions=allowed_mentions
                )

                print("✅ Состав партий обновлён.")
                return

            except discord.NotFound:

                print("⚠️ Старое сообщение состава не найдено.")

            except discord.Forbidden:

                print("❌ Нет права редактировать сообщение состава.")
                return

        try:

            message = await channel.send(
                content,
                allowed_mentions=allowed_mentions,
                silent=True
            )

            save_message_id(message.id)

            print(
                f"✅ Создано сообщение состава. ID: {message.id}"
            )

        except discord.Forbidden:

            print(
                "❌ Нет права отправлять сообщения в канал состава."
            )


# =========================================================
# МОДАЛЬНОЕ ОКНО ПРИЧИНЫ ОТКАЗА
# =========================================================

class RejectReasonModal(discord.ui.Modal):

    def __init__(self, user_id):

        super().__init__(
            title="Причина отказа"
        )

        self.user_id = user_id

        self.reason = discord.ui.TextInput(
            label="Укажите причину отказа",
            placeholder="Например: руководство партии не согласно с переводом",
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


# =========================================================
# ПАНЕЛЬ ПЕРЕВОДОВ
# =========================================================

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
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):

        if interaction.guild is None:
            return

        if interaction.guild.id != GUILD_ID:

            await interaction.response.send_message(
                "❌ Этот бот здесь не работает.",
                ephemeral=True
            )

            return

        member = interaction.guild.get_member(
            interaction.user.id
        )

        if member is None:

            await interaction.response.send_message(
                "❌ Пользователь не найден.",
                ephemeral=True
            )

            return

        current_party = get_member_party(member)

        if current_party is None:

            await interaction.response.send_message(
                "❌ У вас нет роли политической партии.",
                ephemeral=True
            )

            return

        if member.id in active_requests:

            await interaction.response.send_message(
                "⚠️ У вас уже есть активная заявка.",
                ephemeral=True
            )

            return

        view = PartySelectView(
            member.id,
            current_party
        )

        settings = PARTIES[current_party]

        await interaction.response.send_message(

            (
                "🔄 **Перевод между партиями**\n\n"
                f"Ваша текущая партия:\n"
                f"{settings['emoji']} **{current_party}**\n\n"
                "Выберите партию, в которую хотите перейти:"
            ),

            view=view,
            ephemeral=True
        )


# =========================================================
# ВЫБОР ПАРТИИ
# =========================================================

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

            button = discord.ui.Button(
                label=party_name,
                emoji=settings["emoji"],
                style=discord.ButtonStyle.secondary
            )

            button.callback = self.make_callback(
                party_name
            )

            self.add_item(button)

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

            current_party = get_member_party(member)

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
                    "⚠️ У вас уже есть активная заявка.",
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


# =========================================================
# КНОПКИ ЗАЯВКИ
# =========================================================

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
                "❌ Только председатель или зам. председателя могут отклонять заявки.",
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


# =========================================================
# СОЗДАНИЕ ЗАЯВКИ
# =========================================================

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

        mentions = []

        for role in roles:

            if role is not None:
                mentions.append(role.mention)

        mention_text = " ".join(mentions)

        embed = discord.Embed(

            title="🔄 Заявка на перевод между партиями",

            description=(

                f"👤 **Заявитель:** {member.mention}\n\n"

                f"🏛️ **Текущая партия:**\n"
                f"{old_settings['emoji']} **{from_party}**\n\n"

                f"➡️ **Новая партия:**\n"
                f"{new_settings['emoji']} **{to_party}**\n\n"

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

            content=mention_text,

            embed=embed,

            view=ApprovalView(
                member.id
            ),

            allowed_mentions=discord.AllowedMentions(
                users=False,
                roles=True,
                everyone=False
            )
        )

        active_requests[
            member.id
        ]["message_id"] = message.id

        await interaction.response.send_message(

            (
                "✅ **Заявка отправлена!**\n\n"
                f"Вы подали заявку на перевод из "
                f"**{from_party}** в **{to_party}**.\n\n"
                "Ожидается одобрение руководства обеих партий."
            ),

            ephemeral=True
        )


# =========================================================
# ЛС ОБ ОДОБРЕНИИ
# =========================================================

async def send_approved_dm(
    member,
    from_party,
    to_party
):

    try:

        embed = discord.Embed(

            title="✅ Перевод одобрен",

            description=(

                "Ваша заявка на перевод между "
                "политическими партиями **одобрена**.\n\n"

                f"🏛️ **Бывшая партия:** {from_party}\n\n"

                f"➡️ **Новая партия:** {to_party}\n\n"

                "🔄 Ваши роли были автоматически изменены."
            ),

            color=discord.Color.green()
        )

        await member.send(
            embed=embed
        )

        print(
            f"📨 ЛС об одобрении отправлено: {member}"
        )

    except discord.Forbidden:

        print(
            f"⚠️ Не удалось отправить ЛС пользователю {member}."
        )

    except Exception as e:

        print(
            f"⚠️ Ошибка отправки ЛС: {e}"
        )


# =========================================================
# ЛС ОБ ОТКАЗЕ
# =========================================================

async def send_rejected_dm(
    member,
    from_party,
    to_party,
    reason,
    rejected_by
):

    try:

        embed = discord.Embed(

            title="❌ Перевод отклонён",

            description=(

                "Ваша заявка на перевод между "
                "политическими партиями **отклонена**.\n\n"

                f"🏛️ **Текущая партия:** {from_party}\n\n"

                f"➡️ **Партия назначения:** {to_party}\n\n"

                f"👤 **Решение принял:** {rejected_by.mention}\n\n"

                "━━━━━━━━━━━━━━━━━━━━\n\n"

                f"📝 **Причина отказа:**\n"
                f"{reason}\n\n"

                "Ваши роли **не изменены**."
            ),

            color=discord.Color.red()
        )

        embed.set_footer(
            text="Система переводов между партиями"
        )

        await member.send(
            embed=embed
        )

        print(
            f"📨 ЛС об отказе отправлено: {member}"
        )

    except discord.Forbidden:

        print(
            f"⚠️ Не удалось отправить ЛС пользователю {member}."
        )

    except Exception as e:

        print(
            f"⚠️ Ошибка отправки ЛС: {e}"
        )


# =========================================================
# ОДОБРЕНИЕ
# =========================================================

async def approve_request(
    interaction,
    user_id
):

    async with request_lock:

        request = active_requests.get(user_id)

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
                "❌ Только председатель или зам. председателя могут одобрять заявки.",
                ephemeral=True
            )

            return

        from_party = request["from_party"]
        to_party = request["to_party"]

        if manager_party == from_party:

            if request["from_approved"]:

                await interaction.response.send_message(
                    "⚠️ Ваша партия уже одобрила заявку.",
                    ephemeral=True
                )

                return

            request["from_approved"] = True

        elif manager_party == to_party:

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
            and
            request["to_approved"]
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

            "✅ Ваше одобрение принято. Ожидается решение второй стороны.",

            ephemeral=True
        )

        await update_request_message(
            interaction.guild,
            request,
            user_id
        )


# =========================================================
# ОТКЛОНЕНИЕ
# =========================================================

async def reject_request(
    interaction,
    user_id,
    reason
):

    async with request_lock:

        request = active_requests.get(user_id)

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
                "❌ Только руководство партии может отклонить заявку.",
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

                        f"👤 **Заявитель:** {applicant_text}\n\n"

                        f"🏛️ **Из:** "
                        f"{request['from_party']}\n\n"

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

            except Exception as e:

                print(
                    f"Ошибка обновления заявки: {e}"
                )

        if member is not None:

            await send_rejected_dm(

                member,

                request["from_party"],

                request["to_party"],

                reason,

                interaction.user
            )

        del active_requests[user_id]

        await interaction.response.send_message(

            "❌ **Заявка отклонена.**\n\n"
            "Причина сохранена, пользователь уведомлён в ЛС.",

            ephemeral=True
        )


# =========================================================
# ЗАВЕРШЕНИЕ ПЕРЕВОДА
# =========================================================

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

    for role_id in [

        old_settings["member_role"],
        old_settings["chairman_role"],
        old_settings["deputy_role"]

    ]:

        role = interaction.guild.get_role(role_id)

        if role is not None and role in member.roles:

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

            (
                "❌ Не удалось изменить роли.\n\n"
                "Проверь, что роль бота находится "
                "**выше всех партийных ролей**."
            ),

            ephemeral=True
        )

        return

    except Exception as e:

        print(
            f"Ошибка изменения ролей: {e}"
        )

        await interaction.response.send_message(
            "❌ Произошла ошибка при изменении ролей.",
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

                    f"🏛️ **Старая партия:**\n"
                    f"{old_settings['emoji']} "
                    f"**{from_party}**\n\n"

                    f"➡️ **Новая партия:**\n"
                    f"{new_settings['emoji']} "
                    f"**{to_party}**\n\n"

                    "━━━━━━━━━━━━━━━━━━━━\n\n"

                    "✅ Обе стороны одобрили перевод.\n"
                    "🔄 Роли пользователя автоматически изменены."
                ),

                color=discord.Color.green()
            )

            await message.edit(

                content="✅ **ПЕРЕВОД ЗАВЕРШЁН**",

                embed=embed,

                view=None
            )

        except Exception as e:

            print(
                f"Ошибка обновления заявки: {e}"
            )

    await send_approved_dm(
        member,
        from_party,
        to_party
    )

    del active_requests[member.id]

    await interaction.response.send_message(

        (
            "🎉 **Перевод успешно завершён!**\n\n"
            f"Пользователь переведён из **{from_party}** "
            f"в **{to_party}**.\n\n"
            "📨 Пользователь получил уведомление в ЛС."
        ),

        ephemeral=True
    )

    await update_message()


# =========================================================
# ОБНОВЛЕНИЕ ЗАЯВКИ
# =========================================================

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

        member = guild.get_member(user_id)

        if member is None:
            return

        from_status = (
            "✅ Одобрено"
            if request["from_approved"]
            else "⏳ Ожидается"
        )

        to_status = (
            "✅ Одобрено"
            if request["to_approved"]
            else "⏳ Ожидается"
        )

        embed = discord.Embed(

            title="🔄 Заявка на перевод",

            description=(

                f"👤 **Заявитель:** {member.mention}\n\n"

                f"🏛️ **Из:** "
                f"{request['from_party']}\n\n"

                f"➡️ **В:** "
                f"{request['to_party']}\n\n"

                "━━━━━━━━━━━━━━━━━━━━\n\n"

                "Для завершения перевода необходимо "
                "одобрение обеих сторон."
            ),

            color=discord.Color.orange()
        )

        embed.add_field(
            name=f"🏛️ {request['from_party']}",
            value=from_status,
            inline=True
        )

        embed.add_field(
            name=f"🏛️ {request['to_party']}",
            value=to_status,
            inline=True
        )

        await message.edit(
            embed=embed
        )

    except Exception as e:

        print(
            f"Ошибка обновления заявки: {e}"
        )


# =========================================================
# СОЗДАНИЕ ПАНЕЛИ
# =========================================================

async def create_transfer_panel():

    guild = bot.get_guild(GUILD_ID)

    if guild is None:

        print(
            "❌ Сервер для панели переводов не найден."
        )

        return

    channel = guild.get_channel(
        TRANSFER_CHANNEL_ID
    )

    if channel is None:

        print(
            "❌ Канал переводов не найден."
        )

        return

    panel_id = load_panel_id()

    if panel_id:

        try:

            message = await channel.fetch_message(
                panel_id
            )

            await message.edit(
                view=TransferPanel()
            )

            print(
                f"✅ Панель переводов уже существует. ID: {message.id}"
            )

            return

        except discord.NotFound:

            print(
                "⚠️ Старая панель не найдена. Создаю новую."
            )

        except discord.Forbidden:

            print(
                "❌ Нет доступа к каналу переводов."
            )

            return

    embed = discord.Embed(

        title="🔄 Перевод между партиями",

        description=(

            "Хотите перейти в другую политическую партию?\n\n"

            "Нажмите кнопку ниже и выберите партию, "
            "в которую хотите перевестись.\n\n"

            "━━━━━━━━━━━━━━━━━━━━\n\n"

            "📋 **Как проходит перевод:**\n\n"

            "1️⃣ Нажмите кнопку перевода\n\n"

            "2️⃣ Выберите желаемую партию\n\n"

            "3️⃣ Руководство обеих партий рассмотрит заявку\n\n"

            "4️⃣ После двух одобрений роли будут "
            "изменены автоматически"
        ),

        color=discord.Color.blurple()
    )

    embed.set_footer(
        text="Система переводов между партиями"
    )

    message = await channel.send(

        embed=embed,

        view=TransferPanel(),

        silent=True
    )

    save_panel_id(message.id)

    print(
        f"✅ Панель переводов создана. ID: {message.id}"
    )


# =========================================================
# BOT READY
# =========================================================

@bot.event
async def on_ready():

    print("========================================")
    print("🤖 ОСНОВНОЙ БОТ ЗАПУЩЕН!")
    print(f"👤 Бот: {bot.user}")
    print(f"🏠 Сервер: {GUILD_ID}")
    print(f"📋 Канал состава: {CHANNEL_ID}")
    print(f"🔄 Канал переводов: {TRANSFER_CHANNEL_ID}")
    print("========================================")

    bot.add_view(TransferPanel())

    await update_message()

    await create_transfer_panel()


# =========================================================
# СОБЫТИЯ УЧАСТНИКОВ
# =========================================================

@bot.event
async def on_member_join(member):

    if member.guild.id != GUILD_ID:
        return

    print(
        f"👤 Новый участник: {member}"
    )

    await update_message()


@bot.event
async def on_member_remove(member):

    if member.guild.id != GUILD_ID:
        return

    print(
        f"🚪 Участник покинул сервер: {member}"
    )

    await update_message()


@bot.event
async def on_member_update(before, after):

    if after.guild.id != GUILD_ID:
        return

    before_roles = {
        role.id for role in before.roles
    }

    after_roles = {
        role.id for role in after.roles
    }

    if before_roles != after_roles:

        print(
            f"🔄 Изменились роли у {after}"
        )

        await update_message()


# =========================================================
# ЗАПУСК
# =========================================================

if not TOKEN:

    print("========================================")
    print("❌ DISCORD_TOKEN НЕ НАЙДЕН!")
    print("========================================")
    print("")
    print("Проверь файл .env:")
    print("")
    print("DISCORD_TOKEN=ТВОЙ_ТОКЕН")
    print("")

else:

    print("========================================")
    print("🔑 Токен найден.")
    print("🚀 Запускаю основного бота...")
    print("========================================")

    bot.run(TOKEN)