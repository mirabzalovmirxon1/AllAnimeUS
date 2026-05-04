from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, update, or_, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
from database import AsyncSessionLocal, RequiredChannel, Anime, Season, Episode


# ─── Channel CRUD ────────────────────────────────────────────────────────────

async def get_active_channels() -> List[RequiredChannel]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(RequiredChannel).where(RequiredChannel.is_active == True)
        )
        return result.scalars().all()


async def add_channel(channel_id: str, channel_name: str, channel_link: str) -> RequiredChannel:
    async with AsyncSessionLocal() as session:
        channel = RequiredChannel(
            channel_id=channel_id,
            channel_name=channel_name,
            channel_link=channel_link
        )
        session.add(channel)
        await session.commit()
        await session.refresh(channel)
        return channel


async def remove_channel(channel_id: str) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            delete(RequiredChannel).where(RequiredChannel.channel_id == channel_id)
        )
        await session.commit()
        return result.rowcount > 0


async def get_all_channels() -> List[RequiredChannel]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(RequiredChannel))
        return result.scalars().all()


# ─── Anime CRUD ───────────────────────────────────────────────────────────────

async def search_anime(query: str) -> List[Anime]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Anime).where(
                Anime.is_active == True,
                or_(
                    Anime.code.ilike(f"%{query}%"),
                    Anime.name.ilike(f"%{query}%")
                )
            ).limit(10)
        )
        return result.scalars().all()


async def get_anime_by_id(anime_id: int) -> Optional[Anime]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Anime)
            .options(selectinload(Anime.seasons).selectinload(Season.episodes))
            .where(Anime.id == anime_id, Anime.is_active == True)
        )
        return result.scalar_one_or_none()


async def get_anime_by_code(code: str) -> Optional[Anime]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Anime).where(Anime.code == code.upper(), Anime.is_active == True)
        )
        return result.scalar_one_or_none()


async def get_all_animes() -> List[Anime]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Anime).order_by(Anime.name)
        )
        return result.scalars().all()


async def add_anime(code: str, name: str, description: str = None) -> Anime:
    async with AsyncSessionLocal() as session:
        anime = Anime(code=code.upper(), name=name, description=description)
        session.add(anime)
        await session.commit()
        await session.refresh(anime)
        return anime


async def update_anime(anime_id: int, **kwargs) -> bool:
    if "code" in kwargs:
        kwargs["code"] = kwargs["code"].upper()
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            update(Anime).where(Anime.id == anime_id).values(**kwargs)
        )
        await session.commit()
        return result.rowcount > 0


async def delete_anime(anime_id: int) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            update(Anime).where(Anime.id == anime_id).values(is_active=False)
        )
        await session.commit()
        return result.rowcount > 0


# ─── Season CRUD ─────────────────────────────────────────────────────────────

async def get_seasons_by_anime(anime_id: int) -> List[Season]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Season)
            .where(Season.anime_id == anime_id)
            .order_by(Season.season_number)
        )
        return result.scalars().all()


async def add_season(anime_id: int, season_number: int, season_name: str = None) -> Season:
    async with AsyncSessionLocal() as session:
        season = Season(anime_id=anime_id, season_number=season_number, season_name=season_name)
        session.add(season)
        await session.commit()
        await session.refresh(season)
        return season


async def delete_season(season_id: int) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            delete(Season).where(Season.id == season_id)
        )
        await session.commit()
        return result.rowcount > 0


async def get_season_by_id(season_id: int) -> Optional[Season]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Season)
            .options(selectinload(Season.episodes))
            .where(Season.id == season_id)
        )
        return result.scalar_one_or_none()


# ─── Episode CRUD ─────────────────────────────────────────────────────────────

async def get_episodes_by_season(season_id: int) -> List[Episode]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Episode)
            .where(Episode.season_id == season_id)
            .order_by(Episode.episode_number)
        )
        return result.scalars().all()


async def add_episode(season_id: int, episode_number: int, title: str = None, description: str = None) -> Episode:
    async with AsyncSessionLocal() as session:
        episode = Episode(
            season_id=season_id,
            episode_number=episode_number,
            title=title,
            description=description
        )
        session.add(episode)
        await session.commit()
        await session.refresh(episode)
        return episode


async def delete_episode(episode_id: int) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            delete(Episode).where(Episode.id == episode_id)
        )
        await session.commit()
        return result.rowcount > 0


# ─── Join Request CRUD ────────────────────────────────────────────────────────

async def save_join_request(user_id: int, channel_id: str):
    """Save that user joined a private channel via invite link."""
    from database import UserJoinRequest
    async with AsyncSessionLocal() as session:
        # Avoid duplicates
        existing = await session.execute(
            select(UserJoinRequest).where(
                UserJoinRequest.user_id == user_id,
                UserJoinRequest.channel_id == channel_id
            )
        )
        if not existing.scalar_one_or_none():
            session.add(UserJoinRequest(user_id=user_id, channel_id=channel_id))
            await session.commit()


async def has_user_joined(user_id: int, channel_id: str) -> bool:
    """Check if user has a recorded join request for a private channel."""
    from database import UserJoinRequest
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(UserJoinRequest).where(
                UserJoinRequest.user_id == user_id,
                UserJoinRequest.channel_id == channel_id
            )
        )
        return result.scalar_one_or_none() is not None


# ─── Video CRUD ───────────────────────────────────────────────────────────────

async def set_episode_video(episode_id: int, file_id: str) -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            update(Episode).where(Episode.id == episode_id).values(video_file_id=file_id)
        )
        await session.commit()
        return result.rowcount > 0


async def get_episode_by_id(episode_id: int) -> Optional[Episode]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Episode).where(Episode.id == episode_id)
        )
        return result.scalar_one_or_none()
