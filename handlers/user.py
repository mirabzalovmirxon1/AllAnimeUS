from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, ChatJoinRequest
from aiogram.filters import CommandStart

import crud
from subscription import check_user_subscriptions, build_subscription_keyboard

router = Router()

BLOCKED_CONTENT_TYPES = {
    "video", "document", "audio", "voice", "video_note",
    "photo", "sticker", "animation", "contact", "location",
    "venue", "poll", "dice", "game"
}


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Search Anime", callback_data="search_anime")],
        [InlineKeyboardButton(text="📋 All Anime", callback_data="all_animes")],
    ])


async def subscription_guard(event, bot: Bot) -> bool:
    user_id = event.from_user.id
    send = event.answer if isinstance(event, Message) else event.message.answer
    all_ok, unsubscribed = await check_user_subscriptions(bot, user_id)
    if not all_ok:
        await send(
            "🔒 Please subscribe to all required channels to use this bot:",
            reply_markup=build_subscription_keyboard(unsubscribed)
        )
        return False
    return True


# ─── ChatJoinRequest (private channels) ──────────────────────────────────────

@router.chat_join_request()
async def on_join_request(update: ChatJoinRequest, bot: Bot):
    user_id = update.from_user.id
    channel_id = str(update.chat.id)
    await crud.save_join_request(user_id, channel_id)
    try:
        await bot.approve_chat_join_request(chat_id=update.chat.id, user_id=user_id)
    except Exception:
        pass


# ─── /start ──────────────────────────────────────────────────────────────────

@router.message(CommandStart())
async def start_handler(message: Message, bot: Bot):
    if not await subscription_guard(message, bot):
        return
    await message.answer(
        f"👋 Welcome, <b>{message.from_user.first_name}</b>!\n\n"
        "🎌 Welcome to <b>Anime Bot</b>!\n\n"
        "Type an anime name or code, or use the buttons below:",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard()
    )


# ─── Block media from regular users ──────────────────────────────────────────

@router.message(F.content_type.in_(BLOCKED_CONTENT_TYPES))
async def block_media(message: Message):
    await message.answer(
        "⛔ Sharing files, videos, or media is not allowed in this bot.\n"
        "Please type an anime name or code to search."
    )


# ─── Check subscription ───────────────────────────────────────────────────────

@router.callback_query(F.data == "check_subscription")
async def check_subscription_callback(callback: CallbackQuery, bot: Bot):
    all_ok, unsubscribed = await check_user_subscriptions(bot, callback.from_user.id)
    if all_ok:
        await callback.message.edit_text(
            "✅ Great! You are subscribed to all channels.\n\nType an anime name or code to search:",
            reply_markup=main_menu_keyboard()
        )
    else:
        await callback.message.edit_text(
            "❌ You have not subscribed to all required channels yet!\n\nPlease subscribe:",
            reply_markup=build_subscription_keyboard(unsubscribed)
        )
    await callback.answer()


# ─── Search prompt ────────────────────────────────────────────────────────────

@router.callback_query(F.data == "search_anime")
async def search_anime_prompt(callback: CallbackQuery, bot: Bot):
    if not await subscription_guard(callback, bot):
        await callback.answer()
        return
    await callback.message.answer("🔍 Type the anime name or code:")
    await callback.answer()


# ─── All anime list ───────────────────────────────────────────────────────────

@router.callback_query(F.data == "all_animes")
async def all_animes_handler(callback: CallbackQuery, bot: Bot):
    if not await subscription_guard(callback, bot):
        await callback.answer()
        return
    animes = await crud.get_all_animes()
    active = [a for a in animes if a.is_active]
    if not active:
        await callback.message.answer("📭 No anime available yet.")
        await callback.answer()
        return
    buttons = [
        [InlineKeyboardButton(text=f"🎌 [{a.code}] {a.name}", callback_data=f"anime_{a.id}")]
        for a in active
    ]
    buttons.append([InlineKeyboardButton(text="🏠 Home", callback_data="home")])
    await callback.message.answer(
        f"📋 <b>All Anime ({len(active)}):</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()


# ─── Home ─────────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "home")
async def home_handler(callback: CallbackQuery):
    await callback.message.answer("🏠 Home:", reply_markup=main_menu_keyboard())
    await callback.answer()


# ─── Anime → seasons ──────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("anime_"))
async def anime_detail_handler(callback: CallbackQuery, bot: Bot):
    if not await subscription_guard(callback, bot):
        await callback.answer()
        return

    anime_id = int(callback.data.split("_")[1])
    anime = await crud.get_anime_by_id(anime_id)
    if not anime:
        await callback.answer("Anime not found.", show_alert=True)
        return

    seasons = await crud.get_seasons_by_anime(anime_id)
    if not seasons:
        await callback.message.answer(
            f"🎌 <b>{anime.name}</b>\n\n📭 No seasons available yet.",
            parse_mode="HTML"
        )
        await callback.answer()
        return

    buttons = [
        [InlineKeyboardButton(
            text=f"📺 {s.season_name or f'Season {s.season_number}'}",
            callback_data=f"season_{s.id}"
        )]
        for s in seasons
    ]
    buttons.append([InlineKeyboardButton(text="◀️ Back", callback_data="all_animes")])

    desc = f"\n\n📝 {anime.description}" if anime.description else ""
    await callback.message.answer(
        f"🎌 <b>{anime.name}</b> [{anime.code}]{desc}\n\n📺 <b>Seasons ({len(seasons)}):</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()


# ─── Season → episodes list ───────────────────────────────────────────────────

@router.callback_query(F.data.startswith("season_"))
async def season_episodes_handler(callback: CallbackQuery, bot: Bot):
    if not await subscription_guard(callback, bot):
        await callback.answer()
        return

    season_id = int(callback.data.split("_")[1])
    season = await crud.get_season_by_id(season_id)
    if not season:
        await callback.answer("Season not found.", show_alert=True)
        return

    episodes = await crud.get_episodes_by_season(season_id)
    if not episodes:
        await callback.message.answer("📭 No episodes in this season yet.")
        await callback.answer()
        return

    season_label = season.season_name or f"Season {season.season_number}"
    buttons = []
    for ep in episodes:
        has_video = "🎬" if ep.video_file_id else "📄"
        title = f" — {ep.title}" if ep.title else ""
        buttons.append([
            InlineKeyboardButton(
                text=f"{has_video} Episode {ep.episode_number}{title}",
                callback_data=f"episode_{ep.id}"
            )
        ])
    buttons.append([InlineKeyboardButton(text="◀️ Back", callback_data=f"anime_{season.anime_id}")])
    buttons.append([InlineKeyboardButton(text="🏠 Home", callback_data="home")])

    await callback.message.answer(
        f"📺 <b>{season_label}</b> — Select an episode:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()


# ─── Episode → send video ─────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("episode_"))
async def episode_video_handler(callback: CallbackQuery, bot: Bot):
    if not await subscription_guard(callback, bot):
        await callback.answer()
        return

    episode_id = int(callback.data.split("_")[1])
    episode = await crud.get_episode_by_id(episode_id)
    if not episode:
        await callback.answer("Episode not found.", show_alert=True)
        return

    if not episode.video_file_id:
        await callback.message.answer(
            f"⏳ <b>Episode {episode.episode_number}</b> — Video not uploaded yet.\n\n"
            "Please check back later!",
            parse_mode="HTML"
        )
        await callback.answer()
        return

    caption = f"🎬 <b>Episode {episode.episode_number}</b>"
    if episode.title:
        caption += f" — {episode.title}"
    if episode.description:
        caption += f"\n\n📝 {episode.description}"
    caption += "\n\n🔒 <i>This video cannot be forwarded or downloaded.</i>"

    await bot.send_video(
        chat_id=callback.from_user.id,
        video=episode.video_file_id,
        caption=caption,
        parse_mode="HTML",
        protect_content=True      # ← forward va download bloklanadi
    )
    await callback.answer()


# ─── Text search ─────────────────────────────────────────────────────────────

@router.message(F.text)
async def text_search_handler(message: Message, bot: Bot):
    if not await subscription_guard(message, bot):
        return

    query = message.text.strip()
    if query.startswith("/"):
        return

    results = await crud.search_anime(query)
    if not results:
        await message.answer(
            f"❌ No results found for '<b>{query}</b>'.\n\nTry a different name or code.",
            parse_mode="HTML",
            reply_markup=main_menu_keyboard()
        )
        return

    buttons = [
        [InlineKeyboardButton(text=f"🎌 [{a.code}] {a.name}", callback_data=f"anime_{a.id}")]
        for a in results
    ]
    buttons.append([InlineKeyboardButton(text="🏠 Home", callback_data="home")])
    await message.answer(
        f"🔍 <b>Results for '{query}' ({len(results)}):</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )