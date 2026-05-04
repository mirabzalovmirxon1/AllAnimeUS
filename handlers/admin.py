from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import crud
from config import settings

router = Router()


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids_list


# ─── FSM States ──────────────────────────────────────────────────────────────

class AddChannelState(StatesGroup):
    channel_id = State()
    channel_name = State()
    channel_link = State()

class AddAnimeState(StatesGroup):
    code = State()
    name = State()
    description = State()

class EditAnimeState(StatesGroup):
    anime_id = State()
    field = State()
    value = State()

class AddSeasonState(StatesGroup):
    anime_id = State()
    season_number = State()
    season_name = State()

class EditSeasonState(StatesGroup):
    season_id = State()
    field = State()
    value = State()

class AddEpisodeState(StatesGroup):
    season_id = State()
    episode_number = State()
    title = State()
    description = State()

class EditEpisodeState(StatesGroup):
    episode_id = State()
    field = State()
    value = State()

class UploadVideoState(StatesGroup):
    episode_id = State()
    video = State()


# ─── Keyboards ────────────────────────────────────────────────────────────────

def admin_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Manage Channels", callback_data="admin_channels")],
        [InlineKeyboardButton(text="🎌 Manage Anime", callback_data="admin_animes")],
        [InlineKeyboardButton(text="🎬 Upload Video", callback_data="admin_upload_video")],
        [InlineKeyboardButton(text="📊 Statistics", callback_data="admin_stats")],
    ])

def cancel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Cancel", callback_data="admin_cancel")]
    ])

def skip_cancel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏭ Skip", callback_data="skip"),
         InlineKeyboardButton(text="❌ Cancel", callback_data="admin_cancel")]
    ])

def back_home_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Admin Panel", callback_data="admin_home")]
    ])


async def admin_check(event) -> bool:
    user_id = event.from_user.id
    if not is_admin(user_id):
        if isinstance(event, Message):
            await event.answer("⛔ You don't have admin rights!")
        else:
            await event.answer("⛔ You don't have admin rights!", show_alert=True)
        return False
    return True


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN ADMIN PANEL
# ═══════════════════════════════════════════════════════════════════════════════

@router.message(Command("admin"))
async def admin_panel(message: Message):
    if not await admin_check(message):
        return
    await message.answer(
        "👑 <b>Admin Panel</b>\n\nWhat would you like to manage?",
        parse_mode="HTML",
        reply_markup=admin_keyboard()
    )

@router.callback_query(F.data == "admin_home")
async def admin_home(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback):
        return
    await state.clear()
    await callback.message.answer(
        "👑 <b>Admin Panel</b>",
        parse_mode="HTML",
        reply_markup=admin_keyboard()
    )
    await callback.answer()

@router.callback_query(F.data == "admin_cancel")
async def admin_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("❌ Cancelled.", reply_markup=admin_keyboard())
    await callback.answer()


# ═══════════════════════════════════════════════════════════════════════════════
# CHANNEL MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "admin_channels")
async def admin_channels(callback: CallbackQuery):
    if not await admin_check(callback):
        return
    await callback.message.answer(
        "📢 <b>Channel Management</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Add Channel", callback_data="admin_add_channel")],
            [InlineKeyboardButton(text="🗑 Remove Channel", callback_data="admin_remove_channel")],
            [InlineKeyboardButton(text="📋 List Channels", callback_data="admin_list_channels")],
            [InlineKeyboardButton(text="◀️ Back", callback_data="admin_home")],
        ])
    )
    await callback.answer()

@router.callback_query(F.data == "admin_list_channels")
async def admin_list_channels(callback: CallbackQuery):
    if not await admin_check(callback):
        return
    channels = await crud.get_all_channels()
    if not channels:
        await callback.message.answer("📭 No channels yet.", reply_markup=back_home_keyboard())
        await callback.answer()
        return
    text = "📢 <b>All Required Channels:</b>\n\n"
    for ch in channels:
        status = "✅" if ch.is_active else "❌"
        text += f"{status} <b>{ch.channel_name}</b>\n🆔 <code>{ch.channel_id}</code>\n🔗 {ch.channel_link}\n\n"
    await callback.message.answer(text, parse_mode="HTML", reply_markup=back_home_keyboard())
    await callback.answer()

@router.callback_query(F.data == "admin_add_channel")
async def admin_add_channel_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback):
        return
    await state.set_state(AddChannelState.channel_id)
    await callback.message.answer(
        "📢 <b>Add Channel — Step 1/3</b>\n\n"
        "Send the channel ID or username:\n"
        "• Public: <code>@anime_world</code>\n"
        "• Private: <code>-1001234567890</code>",
        parse_mode="HTML", reply_markup=cancel_keyboard()
    )
    await callback.answer()

@router.message(AddChannelState.channel_id)
async def add_channel_id(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await state.update_data(channel_id=message.text.strip())
    await state.set_state(AddChannelState.channel_name)
    await message.answer("📝 <b>Step 2/3</b> — Send the channel display name:", parse_mode="HTML", reply_markup=cancel_keyboard())

@router.message(AddChannelState.channel_name)
async def add_channel_name(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await state.update_data(channel_name=message.text.strip())
    await state.set_state(AddChannelState.channel_link)
    await message.answer("🔗 <b>Step 3/3</b> — Send the invite link:\nExample: <code>https://t.me/anime_world</code>", parse_mode="HTML", reply_markup=cancel_keyboard())

@router.message(AddChannelState.channel_link)
async def add_channel_link(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    data = await state.get_data()
    await state.clear()
    try:
        ch = await crud.add_channel(data["channel_id"], data["channel_name"], message.text.strip())
        await message.answer(f"✅ Channel added!\n\n📢 <b>{ch.channel_name}</b>\n🆔 <code>{ch.channel_id}</code>", parse_mode="HTML", reply_markup=back_home_keyboard())
    except Exception as e:
        await message.answer(f"❌ Error: {e}", reply_markup=back_home_keyboard())

@router.callback_query(F.data == "admin_remove_channel")
async def admin_remove_channel(callback: CallbackQuery):
    if not await admin_check(callback):
        return
    channels = await crud.get_all_channels()
    if not channels:
        await callback.answer("No channels.", show_alert=True)
        return
    buttons = [[InlineKeyboardButton(text=f"🗑 {ch.channel_name}", callback_data=f"del_ch_{ch.channel_id}")] for ch in channels]
    buttons.append([InlineKeyboardButton(text="◀️ Back", callback_data="admin_channels")])
    await callback.message.answer("Select channel to remove:", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data.startswith("del_ch_"))
async def delete_channel(callback: CallbackQuery):
    if not await admin_check(callback):
        return
    channel_id = callback.data[7:]
    await crud.remove_channel(channel_id)
    await callback.message.edit_text(f"✅ Channel <code>{channel_id}</code> removed.", parse_mode="HTML")
    await callback.answer()


# ═══════════════════════════════════════════════════════════════════════════════
# ANIME MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "admin_animes")
async def admin_animes(callback: CallbackQuery):
    if not await admin_check(callback):
        return
    await callback.message.answer(
        "🎌 <b>Anime Management</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Add New Anime", callback_data="admin_add_anime")],
            [InlineKeyboardButton(text="📋 Browse & Manage Anime", callback_data="admin_browse_animes")],
            [InlineKeyboardButton(text="◀️ Back", callback_data="admin_home")],
        ])
    )
    await callback.answer()

# ── Add Anime ──────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_add_anime")
async def admin_add_anime_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback):
        return
    await state.set_state(AddAnimeState.code)
    await callback.message.answer(
        "🎌 <b>Add Anime — Step 1/3</b>\n\nSend the anime code (short, uppercase):\nExample: <code>AOT</code>, <code>NARUTO</code>, <code>COTE</code>",
        parse_mode="HTML", reply_markup=cancel_keyboard()
    )
    await callback.answer()

@router.message(AddAnimeState.code)
async def add_anime_code(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await state.update_data(code=message.text.strip().upper())
    await state.set_state(AddAnimeState.name)
    await message.answer("📝 <b>Step 2/3</b> — Send the anime full name:", parse_mode="HTML", reply_markup=cancel_keyboard())

@router.message(AddAnimeState.name)
async def add_anime_name(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await state.update_data(name=message.text.strip())
    await state.set_state(AddAnimeState.description)
    await message.answer("📖 <b>Step 3/3</b> — Send a description (or skip):", parse_mode="HTML", reply_markup=skip_cancel_keyboard())

@router.callback_query(F.data == "skip", AddAnimeState.description)
async def skip_anime_desc(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    try:
        anime = await crud.add_anime(code=data["code"], name=data["name"])
        await callback.message.answer(
            f"✅ <b>Anime added!</b>\n\n🎌 [{anime.code}] {anime.name}\n\nNow add seasons:",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="➕ Add Season", callback_data=f"add_season_{anime.id}")],
                [InlineKeyboardButton(text="◀️ Admin Panel", callback_data="admin_home")],
            ])
        )
    except Exception as e:
        await callback.message.answer(f"❌ Error: {e}", reply_markup=back_home_keyboard())
    await callback.answer()

@router.message(AddAnimeState.description)
async def add_anime_desc(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    data = await state.get_data()
    await state.clear()
    try:
        anime = await crud.add_anime(code=data["code"], name=data["name"], description=message.text.strip())
        await message.answer(
            f"✅ <b>Anime added!</b>\n\n🎌 [{anime.code}] {anime.name}\n\nNow add seasons:",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="➕ Add Season", callback_data=f"add_season_{anime.id}")],
                [InlineKeyboardButton(text="◀️ Admin Panel", callback_data="admin_home")],
            ])
        )
    except Exception as e:
        await message.answer(f"❌ Error: {e}", reply_markup=back_home_keyboard())

# ── Browse Anime ───────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_browse_animes")
async def admin_browse_animes(callback: CallbackQuery):
    if not await admin_check(callback):
        return
    animes = await crud.get_all_animes()
    if not animes:
        await callback.message.answer("📭 No anime yet.", reply_markup=back_home_keyboard())
        await callback.answer()
        return
    buttons = [
        [InlineKeyboardButton(
            text=f"{'✅' if a.is_active else '❌'} [{a.code}] {a.name}",
            callback_data=f"manage_anime_{a.id}"
        )] for a in animes
    ]
    buttons.append([InlineKeyboardButton(text="◀️ Back", callback_data="admin_animes")])
    await callback.message.answer("🎌 <b>Select anime to manage:</b>", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data.startswith("manage_anime_"))
async def manage_anime(callback: CallbackQuery):
    if not await admin_check(callback):
        return
    anime_id = int(callback.data[13:])
    anime = await crud.get_anime_by_id(anime_id)
    if not anime:
        await callback.answer("Anime not found.", show_alert=True)
        return
    seasons = await crud.get_seasons_by_anime(anime_id)
    desc = anime.description or "No description"
    text = (
        f"🎌 <b>[{anime.code}] {anime.name}</b>\n"
        f"📖 {desc}\n"
        f"📺 Seasons: {len(seasons)}\n"
        f"Status: {'✅ Active' if anime.is_active else '❌ Archived'}"
    )
    await callback.message.answer(
        text, parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Edit Name", callback_data=f"edit_anime_name_{anime_id}"),
             InlineKeyboardButton(text="✏️ Edit Code", callback_data=f"edit_anime_code_{anime_id}")],
            [InlineKeyboardButton(text="✏️ Edit Description", callback_data=f"edit_anime_desc_{anime_id}")],
            [InlineKeyboardButton(text="➕ Add Season", callback_data=f"add_season_{anime_id}")],
            [InlineKeyboardButton(text="📺 Manage Seasons", callback_data=f"manage_seasons_{anime_id}")],
            [InlineKeyboardButton(text="🗑 Delete Anime", callback_data=f"del_anime_{anime_id}")],
            [InlineKeyboardButton(text="◀️ Back", callback_data="admin_browse_animes")],
        ])
    )
    await callback.answer()

# ── Edit Anime Fields ──────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("edit_anime_name_"))
async def edit_anime_name_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback): return
    anime_id = int(callback.data[16:])
    await state.update_data(anime_id=anime_id, field="name")
    await state.set_state(EditAnimeState.value)
    await callback.message.answer("✏️ Send the new <b>anime name</b>:", parse_mode="HTML", reply_markup=cancel_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("edit_anime_code_"))
async def edit_anime_code_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback): return
    anime_id = int(callback.data[16:])
    await state.update_data(anime_id=anime_id, field="code")
    await state.set_state(EditAnimeState.value)
    await callback.message.answer("✏️ Send the new <b>anime code</b> (uppercase):", parse_mode="HTML", reply_markup=cancel_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("edit_anime_desc_"))
async def edit_anime_desc_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback): return
    anime_id = int(callback.data[16:])
    await state.update_data(anime_id=anime_id, field="description")
    await state.set_state(EditAnimeState.value)
    await callback.message.answer("✏️ Send the new <b>description</b>:", parse_mode="HTML", reply_markup=cancel_keyboard())
    await callback.answer()

@router.message(EditAnimeState.value)
async def edit_anime_save(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    data = await state.get_data()
    await state.clear()
    value = message.text.strip()
    if data["field"] == "code":
        value = value.upper()
    await crud.update_anime(data["anime_id"], **{data["field"]: value})
    await message.answer(
        f"✅ Anime <b>{data['field']}</b> updated!",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Back to Anime", callback_data=f"manage_anime_{data['anime_id']}")],
        ])
    )

@router.callback_query(F.data.startswith("del_anime_"))
async def del_anime(callback: CallbackQuery):
    if not await admin_check(callback): return
    anime_id = int(callback.data[10:])
    await crud.delete_anime(anime_id)
    await callback.message.edit_text("✅ Anime deleted (archived).")
    await callback.answer()


# ═══════════════════════════════════════════════════════════════════════════════
# SEASON MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data.startswith("manage_seasons_"))
async def manage_seasons(callback: CallbackQuery):
    if not await admin_check(callback): return
    anime_id = int(callback.data[15:])
    seasons = await crud.get_seasons_by_anime(anime_id)
    anime = await crud.get_anime_by_id(anime_id)
    if not seasons:
        await callback.message.answer(
            f"📭 No seasons for <b>{anime.name if anime else ''}</b>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="➕ Add Season", callback_data=f"add_season_{anime_id}")],
                [InlineKeyboardButton(text="◀️ Back", callback_data=f"manage_anime_{anime_id}")],
            ])
        )
        await callback.answer()
        return
    buttons = [
        [InlineKeyboardButton(
            text=f"📺 {s.season_name or f'Season {s.season_number}'}",
            callback_data=f"manage_season_{s.id}"
        )] for s in seasons
    ]
    buttons.append([InlineKeyboardButton(text="➕ Add Season", callback_data=f"add_season_{anime_id}")])
    buttons.append([InlineKeyboardButton(text="◀️ Back", callback_data=f"manage_anime_{anime_id}")])
    await callback.message.answer(
        f"📺 <b>Seasons of {anime.name if anime else ''}:</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("manage_season_"))
async def manage_season(callback: CallbackQuery):
    if not await admin_check(callback): return
    season_id = int(callback.data[14:])
    season = await crud.get_season_by_id(season_id)
    if not season:
        await callback.answer("Season not found.", show_alert=True)
        return
    episodes = await crud.get_episodes_by_season(season_id)
    label = season.season_name or f"Season {season.season_number}"
    await callback.message.answer(
        f"📺 <b>{label}</b>\nEpisodes: {len(episodes)}",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Edit Season Name", callback_data=f"edit_season_name_{season_id}"),
             InlineKeyboardButton(text="✏️ Edit Number", callback_data=f"edit_season_num_{season_id}")],
            [InlineKeyboardButton(text="➕ Add Episode", callback_data=f"add_episode_{season_id}")],
            [InlineKeyboardButton(text="📋 Manage Episodes", callback_data=f"manage_episodes_{season_id}")],
            [InlineKeyboardButton(text="🗑 Delete Season", callback_data=f"del_season_{season_id}")],
            [InlineKeyboardButton(text="◀️ Back", callback_data=f"manage_seasons_{season.anime_id}")],
        ])
    )
    await callback.answer()

# ── Add Season ─────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("add_season_"))
async def add_season_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback): return
    anime_id = int(callback.data[11:])
    await state.update_data(anime_id=anime_id)
    await state.set_state(AddSeasonState.season_number)
    await callback.message.answer("📺 Send the season number (e.g. <code>1</code>):", parse_mode="HTML", reply_markup=cancel_keyboard())
    await callback.answer()

@router.message(AddSeasonState.season_number)
async def add_season_number(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    try:
        await state.update_data(season_number=int(message.text.strip()))
        await state.set_state(AddSeasonState.season_name)
        await message.answer("📝 Send the season name (or skip):\nExample: <code>Season 1</code> or <code>Part 1</code>", parse_mode="HTML", reply_markup=skip_cancel_keyboard())
    except ValueError:
        await message.answer("❌ Please send a number!", reply_markup=cancel_keyboard())

@router.callback_query(F.data == "skip", AddSeasonState.season_name)
async def skip_season_name(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    season = await crud.add_season(anime_id=data["anime_id"], season_number=data["season_number"])
    await callback.message.answer(
        f"✅ <b>Season {season.season_number}</b> added!",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Add Episode", callback_data=f"add_episode_{season.id}")],
            [InlineKeyboardButton(text="➕ Add Another Season", callback_data=f"add_season_{season.anime_id}")],
            [InlineKeyboardButton(text="◀️ Admin Panel", callback_data="admin_home")],
        ])
    )
    await callback.answer()

@router.message(AddSeasonState.season_name)
async def add_season_name(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    data = await state.get_data()
    await state.clear()
    season = await crud.add_season(anime_id=data["anime_id"], season_number=data["season_number"], season_name=message.text.strip())
    await message.answer(
        f"✅ <b>{season.season_name}</b> added!",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Add Episode", callback_data=f"add_episode_{season.id}")],
            [InlineKeyboardButton(text="➕ Add Another Season", callback_data=f"add_season_{season.anime_id}")],
            [InlineKeyboardButton(text="◀️ Admin Panel", callback_data="admin_home")],
        ])
    )

# ── Edit Season ────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("edit_season_name_"))
async def edit_season_name_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback): return
    season_id = int(callback.data[17:])
    await state.update_data(season_id=season_id, field="season_name")
    await state.set_state(EditSeasonState.value)
    await callback.message.answer("✏️ Send the new <b>season name</b>:", parse_mode="HTML", reply_markup=cancel_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("edit_season_num_"))
async def edit_season_num_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback): return
    season_id = int(callback.data[16:])
    await state.update_data(season_id=season_id, field="season_number")
    await state.set_state(EditSeasonState.value)
    await callback.message.answer("✏️ Send the new <b>season number</b>:", parse_mode="HTML", reply_markup=cancel_keyboard())
    await callback.answer()

@router.message(EditSeasonState.value)
async def edit_season_save(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    data = await state.get_data()
    await state.clear()
    season_id = data["season_id"]
    field = data["field"]
    value = int(message.text.strip()) if field == "season_number" else message.text.strip()
    async with __import__("database").AsyncSessionLocal() as session:
        from sqlalchemy import update as sa_update
        from database import Season
        await session.execute(sa_update(Season).where(Season.id == season_id).values(**{field: value}))
        await session.commit()
    await message.answer(
        "✅ Season updated!",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Back to Season", callback_data=f"manage_season_{season_id}")],
        ])
    )

@router.callback_query(F.data.startswith("del_season_"))
async def del_season(callback: CallbackQuery):
    if not await admin_check(callback): return
    season_id = int(callback.data[11:])
    season = await crud.get_season_by_id(season_id)
    anime_id = season.anime_id if season else None
    await crud.delete_season(season_id)
    await callback.message.edit_text("✅ Season deleted.")
    if anime_id:
        await callback.message.answer(
            "Go back:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="◀️ Back to Anime", callback_data=f"manage_anime_{anime_id}")],
            ])
        )
    await callback.answer()


# ═══════════════════════════════════════════════════════════════════════════════
# EPISODE MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data.startswith("manage_episodes_"))
async def manage_episodes(callback: CallbackQuery):
    if not await admin_check(callback): return
    season_id = int(callback.data[16:])
    episodes = await crud.get_episodes_by_season(season_id)
    season = await crud.get_season_by_id(season_id)
    if not episodes:
        await callback.message.answer(
            "📭 No episodes yet.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="➕ Add Episode", callback_data=f"add_episode_{season_id}")],
                [InlineKeyboardButton(text="◀️ Back", callback_data=f"manage_season_{season_id}")],
            ])
        )
        await callback.answer()
        return
    buttons = []
    for ep in episodes:
        has_video = "🎬" if ep.video_file_id else "📄"
        title = f" — {ep.title}" if ep.title else ""
        buttons.append([
            InlineKeyboardButton(
                text=f"{has_video} Ep {ep.episode_number}{title}",
                callback_data=f"manage_episode_{ep.id}"
            )
        ])
    buttons.append([InlineKeyboardButton(text="➕ Add Episode", callback_data=f"add_episode_{season_id}")])
    buttons.append([InlineKeyboardButton(text="◀️ Back", callback_data=f"manage_season_{season_id}")])
    label = season.season_name or f"Season {season.season_number}" if season else "Season"
    await callback.message.answer(
        f"📋 <b>Episodes of {label}:</b>\n🎬 = has video  📄 = no video",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("manage_episode_"))
async def manage_episode(callback: CallbackQuery):
    if not await admin_check(callback): return
    episode_id = int(callback.data[15:])
    episode = await crud.get_episode_by_id(episode_id)
    if not episode:
        await callback.answer("Episode not found.", show_alert=True)
        return
    video_status = "✅ Has video" if episode.video_file_id else "❌ No video"
    text = (
        f"🎬 <b>Episode {episode.episode_number}</b>\n"
        f"📝 Title: {episode.title or 'None'}\n"
        f"📖 Description: {episode.description or 'None'}\n"
        f"🎥 Video: {video_status}"
    )
    await callback.message.answer(
        text, parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Edit Number", callback_data=f"edit_ep_num_{episode_id}"),
             InlineKeyboardButton(text="✏️ Edit Title", callback_data=f"edit_ep_title_{episode_id}")],
            [InlineKeyboardButton(text="✏️ Edit Description", callback_data=f"edit_ep_desc_{episode_id}")],
            [InlineKeyboardButton(text="🎬 Upload/Replace Video", callback_data=f"upload_video_{episode_id}")],
            [InlineKeyboardButton(text="🗑 Delete Episode", callback_data=f"del_episode_{episode_id}")],
            [InlineKeyboardButton(text="◀️ Back", callback_data=f"manage_episodes_{episode.season_id}")],
        ])
    )
    await callback.answer()

# ── Add Episode ────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("add_episode_"))
async def add_episode_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback): return
    season_id = int(callback.data[12:])
    await state.update_data(season_id=season_id)
    await state.set_state(AddEpisodeState.episode_number)
    await callback.message.answer("🎬 Send the episode number (e.g. <code>1</code>):", parse_mode="HTML", reply_markup=cancel_keyboard())
    await callback.answer()

@router.message(AddEpisodeState.episode_number)
async def add_episode_number(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    try:
        await state.update_data(episode_number=int(message.text.strip()))
        await state.set_state(AddEpisodeState.title)
        await message.answer("📝 Send the episode title (or skip):", reply_markup=skip_cancel_keyboard())
    except ValueError:
        await message.answer("❌ Please send a number!", reply_markup=cancel_keyboard())

@router.callback_query(F.data == "skip", AddEpisodeState.title)
async def skip_ep_title(callback: CallbackQuery, state: FSMContext):
    await state.update_data(title=None)
    await state.set_state(AddEpisodeState.description)
    await callback.message.answer("📖 Send a description (or skip):", reply_markup=skip_cancel_keyboard())
    await callback.answer()

@router.message(AddEpisodeState.title)
async def add_ep_title(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await state.update_data(title=message.text.strip())
    await state.set_state(AddEpisodeState.description)
    await message.answer("📖 Send a description (or skip):", reply_markup=skip_cancel_keyboard())

@router.callback_query(F.data == "skip", AddEpisodeState.description)
async def skip_ep_desc(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    episode = await crud.add_episode(season_id=data["season_id"], episode_number=data["episode_number"], title=data.get("title"))
    await callback.message.answer(
        f"✅ <b>Episode {episode.episode_number}</b> added!\n\nUpload video now?",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Upload Video Now", callback_data=f"upload_video_{episode.id}")],
            [InlineKeyboardButton(text="➕ Add Another Episode", callback_data=f"add_episode_{episode.season_id}")],
            [InlineKeyboardButton(text="◀️ Admin Panel", callback_data="admin_home")],
        ])
    )
    await callback.answer()

@router.message(AddEpisodeState.description)
async def add_ep_desc(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    data = await state.get_data()
    await state.clear()
    episode = await crud.add_episode(season_id=data["season_id"], episode_number=data["episode_number"], title=data.get("title"), description=message.text.strip())
    await message.answer(
        f"✅ <b>Episode {episode.episode_number}</b> added!\n\nUpload video now?",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Upload Video Now", callback_data=f"upload_video_{episode.id}")],
            [InlineKeyboardButton(text="➕ Add Another Episode", callback_data=f"add_episode_{episode.season_id}")],
            [InlineKeyboardButton(text="◀️ Admin Panel", callback_data="admin_home")],
        ])
    )

# ── Edit Episode ───────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("edit_ep_num_"))
async def edit_ep_num_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback): return
    episode_id = int(callback.data[12:])
    await state.update_data(episode_id=episode_id, field="episode_number")
    await state.set_state(EditEpisodeState.value)
    await callback.message.answer("✏️ Send the new <b>episode number</b>:", parse_mode="HTML", reply_markup=cancel_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("edit_ep_title_"))
async def edit_ep_title_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback): return
    episode_id = int(callback.data[14:])
    await state.update_data(episode_id=episode_id, field="title")
    await state.set_state(EditEpisodeState.value)
    await callback.message.answer("✏️ Send the new <b>episode title</b>:", parse_mode="HTML", reply_markup=cancel_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("edit_ep_desc_"))
async def edit_ep_desc_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback): return
    episode_id = int(callback.data[13:])
    await state.update_data(episode_id=episode_id, field="description")
    await state.set_state(EditEpisodeState.value)
    await callback.message.answer("✏️ Send the new <b>description</b>:", parse_mode="HTML", reply_markup=cancel_keyboard())
    await callback.answer()

@router.message(EditEpisodeState.value)
async def edit_episode_save(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    data = await state.get_data()
    await state.clear()
    episode_id = data["episode_id"]
    field = data["field"]
    value = int(message.text.strip()) if field == "episode_number" else message.text.strip()
    async with __import__("database").AsyncSessionLocal() as session:
        from sqlalchemy import update as sa_update
        from database import Episode
        await session.execute(sa_update(Episode).where(Episode.id == episode_id).values(**{field: value}))
        await session.commit()
    await message.answer(
        f"✅ Episode <b>{field}</b> updated!",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Back to Episode", callback_data=f"manage_episode_{episode_id}")],
        ])
    )

@router.callback_query(F.data.startswith("del_episode_"))
async def del_episode(callback: CallbackQuery):
    if not await admin_check(callback): return
    episode_id = int(callback.data[12:])
    episode = await crud.get_episode_by_id(episode_id)
    season_id = episode.season_id if episode else None
    await crud.delete_episode(episode_id)
    await callback.message.edit_text("✅ Episode deleted.")
    if season_id:
        await callback.message.answer(
            "Go back:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="◀️ Back to Season", callback_data=f"manage_season_{season_id}")],
            ])
        )
    await callback.answer()


# ═══════════════════════════════════════════════════════════════════════════════
# VIDEO UPLOAD
# ═══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "admin_upload_video")
async def admin_upload_video_animes(callback: CallbackQuery):
    if not await admin_check(callback): return
    animes = await crud.get_all_animes()
    active = [a for a in animes if a.is_active]
    if not active:
        await callback.message.answer("📭 No anime yet.", reply_markup=back_home_keyboard())
        await callback.answer()
        return
    buttons = [[InlineKeyboardButton(text=f"🎌 [{a.code}] {a.name}", callback_data=f"uvid_anime_{a.id}")] for a in active]
    buttons.append([InlineKeyboardButton(text="◀️ Back", callback_data="admin_home")])
    await callback.message.answer("🎬 <b>Upload Video — Select Anime:</b>", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data.startswith("uvid_anime_"))
async def uvid_select_season(callback: CallbackQuery):
    if not await admin_check(callback): return
    anime_id = int(callback.data[11:])
    seasons = await crud.get_seasons_by_anime(anime_id)
    if not seasons:
        await callback.answer("No seasons for this anime.", show_alert=True)
        return
    buttons = [[InlineKeyboardButton(text=f"📺 {s.season_name or f'Season {s.season_number}'}", callback_data=f"uvid_season_{s.id}")] for s in seasons]
    buttons.append([InlineKeyboardButton(text="◀️ Back", callback_data="admin_upload_video")])
    await callback.message.answer("📺 Select season:", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data.startswith("uvid_season_"))
async def uvid_select_episode(callback: CallbackQuery):
    if not await admin_check(callback): return
    season_id = int(callback.data[12:])
    episodes = await crud.get_episodes_by_season(season_id)
    if not episodes:
        await callback.answer("No episodes in this season.", show_alert=True)
        return
    buttons = []
    for ep in episodes:
        icon = "✅" if ep.video_file_id else "⬜"
        title = f" — {ep.title}" if ep.title else ""
        buttons.append([InlineKeyboardButton(text=f"{icon} Episode {ep.episode_number}{title}", callback_data=f"upload_video_{ep.id}")])
    season = await crud.get_season_by_id(season_id)
    buttons.append([InlineKeyboardButton(text="◀️ Back", callback_data=f"uvid_anime_{season.anime_id}" if season else "admin_upload_video")])
    await callback.message.answer("🎬 Select episode:\n✅ = has video  ⬜ = no video", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@router.callback_query(F.data.startswith("upload_video_"))
async def upload_video_prompt(callback: CallbackQuery, state: FSMContext):
    if not await admin_check(callback): return
    episode_id = int(callback.data[13:])
    episode = await crud.get_episode_by_id(episode_id)
    if not episode:
        await callback.answer("Episode not found.", show_alert=True)
        return
    await state.update_data(episode_id=episode_id)
    await state.set_state(UploadVideoState.video)
    status = "✅ Has video (will be replaced)" if episode.video_file_id else "⬜ No video yet"
    await callback.message.answer(
        f"🎬 <b>Upload Video</b>\n\n"
        f"Episode {episode.episode_number}"
        f"{f' — {episode.title}' if episode.title else ''}\n"
        f"Status: {status}\n\n"
        f"<b>Send the video file now:</b>",
        parse_mode="HTML",
        reply_markup=cancel_keyboard()
    )
    await callback.answer()

@router.message(UploadVideoState.video, F.video | F.document)
async def receive_video(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    data = await state.get_data()
    episode_id = data["episode_id"]

    # Get file_id from either video or document
    if message.video:
        file_id = message.video.file_id
        file_type = "video"
    elif message.document:
        file_id = message.document.file_id
        file_type = "document"
    else:
        await message.answer("❌ Please send a video file.", reply_markup=cancel_keyboard())
        return

    await state.clear()
    success = await crud.set_episode_video(episode_id, file_id)
    if success:
        await message.answer(
            f"✅ <b>Video uploaded successfully!</b> ({file_type})\n"
            "Users can now watch this episode.\n"
            "Forward & download are disabled.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🎬 Upload Another", callback_data="admin_upload_video")],
                [InlineKeyboardButton(text="◀️ Admin Panel", callback_data="admin_home")],
            ])
        )
    else:
        await message.answer("❌ Failed to save video.", reply_markup=back_home_keyboard())

@router.message(UploadVideoState.video)
async def upload_wrong_type(message: Message):
    await message.answer(
        "❌ Please send a <b>video</b> or <b>document file</b>.\n\n"
        "💡 Tip: To keep original quality, send as a file (document).",
        parse_mode="HTML",
        reply_markup=cancel_keyboard()
    )


# ═══════════════════════════════════════════════════════════════════════════════
# STATISTICS
# ═══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if not await admin_check(callback): return
    animes = await crud.get_all_animes()
    channels = await crud.get_all_channels()
    active = [a for a in animes if a.is_active]
    await callback.message.answer(
        f"📊 <b>Statistics</b>\n\n"
        f"🎌 Total anime: <b>{len(animes)}</b> (active: {len(active)})\n"
        f"📢 Required channels: <b>{len(channels)}</b>",
        parse_mode="HTML",
        reply_markup=back_home_keyboard()
    )
    await callback.answer()