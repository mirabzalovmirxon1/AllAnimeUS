from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest
from typing import List
import crud
from database import RequiredChannel
import logging

logger = logging.getLogger(__name__)


async def check_user_subscriptions(bot: Bot, user_id: int) -> tuple[bool, List[RequiredChannel]]:
    channels = await crud.get_active_channels()
    if not channels:
        return True, []

    unsubscribed = []
    for channel in channels:
        try:
            member = await bot.get_chat_member(chat_id=channel.channel_id, user_id=user_id)
            logger.info(f"Channel {channel.channel_id} | user {user_id} | status: {member.status}")
            if member.status in ("left", "kicked", "banned"):
                unsubscribed.append(channel)
        except TelegramForbiddenError:
            logger.warning(f"Bot has no access to {channel.channel_id} — skipping check")
        except TelegramBadRequest as e:
            if "member list is inaccessible" in str(e):
                from crud import has_user_joined
                joined = await has_user_joined(user_id, channel.channel_id)
                if not joined:
                    unsubscribed.append(channel)
                logger.info(f"Private channel {channel.channel_id} | join_request check: {joined}")
            else:
                logger.warning(f"Bad request for {channel.channel_id}: {e}")
                unsubscribed.append(channel)
        except Exception as e:
            logger.error(f"Unexpected error for {channel.channel_id}: {e}")
            unsubscribed.append(channel)

    return len(unsubscribed) == 0, unsubscribed


def build_subscription_keyboard(unsubscribed_channels: List[RequiredChannel]) -> InlineKeyboardMarkup:
    buttons = []
    for ch in unsubscribed_channels:
        buttons.append([InlineKeyboardButton(text=f"📢 {ch.channel_name}", url=ch.channel_link)])
    buttons.append([InlineKeyboardButton(text="✅ Check Subscription", callback_data="check_subscription")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
