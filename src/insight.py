import os
import json
import time
from instagrapi import Client
import instagrapi.extractors
import instagrapi.mixins.media
from config import INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD, SESSION_FILE, SESSIONS_DIR, LAST_USERNAME_FILE, OUTPUT_DIR
from cache import (
    get_cached_profile, set_cached_profile,
    get_cached_connections, set_cached_connections
)

original_extract_media_v1 = instagrapi.extractors.extract_media_v1
original_extract_resource_v1 = instagrapi.extractors.extract_resource_v1

def patched_extract_media_v1(media):
    if "pk" not in media:
        media["pk"] = media.get("id", "0")
    if "id" not in media:
        media["id"] = media.get("pk", "0")
    if "video_versions" in media:
        if not media["video_versions"]:
            media["video_versions"] = [{"url": "https://example.com", "height": 0, "width": 0}]
    return original_extract_media_v1(media)

def patched_extract_resource_v1(data):
    if "pk" not in data:
        data["pk"] = data.get("id", "0")
    if "id" not in data:
        data["id"] = data.get("pk", "0")
    if "video_versions" in data:
        if not data["video_versions"]:
            data["video_versions"] = [{"url": "https://example.com", "height": 0, "width": 0}]
    return original_extract_resource_v1(data)

instagrapi.extractors.extract_media_v1 = patched_extract_media_v1
instagrapi.extractors.extract_resource_v1 = patched_extract_resource_v1
instagrapi.mixins.media.extract_media_v1 = patched_extract_media_v1


class InstagramInSight:
    def __init__(self, username=None, password=None, session_file=None):
        self.username = username or INSTAGRAM_USERNAME
        self.password = password or INSTAGRAM_PASSWORD
        if not session_file or session_file == SESSION_FILE:
            self.session_file = os.path.join(SESSIONS_DIR, f"session_{self.username}.json")
        else:
            self.session_file = session_file
        self.cl = Client()
        self._login()

    def _login(self):
        last_user_file = LAST_USERNAME_FILE
        last_user = None
        if os.path.exists(last_user_file):
            try:
                with open(last_user_file, "r") as f:
                    last_user = f.read().strip()
            except Exception:
                pass
        if last_user != self.username:
            from cache import clear_cache
            try:
                clear_cache()
            except Exception:
                pass
            try:
                with open(last_user_file, "w") as f:
                    f.write(self.username)
            except Exception:
                pass
        if os.path.exists(self.session_file):
            self.cl.load_settings(self.session_file)
            self.cl.login(self.username, self.password)
        else:
            self.cl.login(self.username, self.password)
            self.cl.dump_settings(self.session_file)

    def get_profile_details(self, target_username):
        cached = get_cached_profile(target_username)
        if cached:
            return cached

        user_id = self.cl.user_id_from_username(target_username)
        user_info = self.cl.user_info(user_id)

        details = {
            "id": user_info.pk,
            "username": user_info.username,
            "full_name": user_info.full_name,
            "is_private": user_info.is_private,
            "is_verified": getattr(user_info, "is_verified", False),
            "profile_pic_url": str(getattr(user_info, "profile_pic_url_hd", user_info.profile_pic_url)),
            "biography": getattr(user_info, "biography", ""),
            "external_url": getattr(user_info, "external_url", ""),
            "media_count": getattr(user_info, "media_count", 0),
            "follower_count": getattr(user_info, "follower_count", 0),
            "following_count": getattr(user_info, "following_count", 0),
        }

        posts_data = []
        try:
            medias = self.cl.user_medias(user_id, 10)
            for m in medias:
                img_url = getattr(m, 'thumbnail_url', None)
                if not img_url and getattr(m, 'resources', []):
                    img_url = getattr(m.resources[0], 'thumbnail_url', None)
                if not img_url:
                    img_url = getattr(m, 'thumbnail_url', "")
                posts_data.append({
                    "id": m.pk,
                    "code": m.code,
                    "caption": m.caption_text if m.caption_text else "",
                    "like_count": m.like_count,
                    "comment_count": m.comment_count,
                    "media_type": m.media_type,
                    "taken_at": str(m.taken_at),
                    "url": f"https://www.instagram.com/p/{m.code}/",
                    "image_url": str(img_url) if img_url else ""
                })
        except Exception:
            pass

        details["recent_posts"] = posts_data
        set_cached_profile(target_username, details)
        return details

    def get_profile_basic(self, target_username):
        cached = get_cached_profile(target_username)
        if cached:
            return cached

        user_id = self.cl.user_id_from_username(target_username)
        user_info = self.cl.user_info(user_id)

        details = {
            "id": user_info.pk,
            "username": user_info.username,
            "full_name": user_info.full_name,
            "is_private": user_info.is_private,
            "is_verified": getattr(user_info, "is_verified", False),
            "profile_pic_url": str(getattr(user_info, "profile_pic_url_hd", user_info.profile_pic_url)),
            "biography": getattr(user_info, "biography", ""),
            "external_url": getattr(user_info, "external_url", ""),
            "media_count": getattr(user_info, "media_count", 0),
            "follower_count": getattr(user_info, "follower_count", 0),
            "following_count": getattr(user_info, "following_count", 0),
            "recent_posts": []
        }

        set_cached_profile(target_username, details)
        return details

    def get_connections(self, target_username):
        cached = get_cached_connections(target_username)
        if cached:
            return cached

        user_id = self.cl.user_id_from_username(target_username)
        
        # Raw API calls to get is_verified since instagrapi's UserShort drops it
        def fetch_raw_users(endpoint):
            users = {}
            max_id = ""
            while True:
                try:
                    res = self.cl.private_request(f'friendships/{user_id}/{endpoint}/', params={"max_id": max_id} if max_id else {})
                    for u in res.get('users', []):
                        users[str(u['pk'])] = u
                    max_id = res.get('next_max_id')
                    if not max_id:
                        break
                    time.sleep(2)
                except Exception as e:
                    print(f"  [API] Error fetching {endpoint}: {e}")
                    break
            return users

        followers = fetch_raw_users("followers")
        following = fetch_raw_users("following")

        all_users = {}
        for uid, u in followers.items():
            is_verified = u.get("is_verified", False)
            all_users[uid] = {
                "id": str(u.get("pk")),
                "username": u.get("username", ""),
                "full_name": u.get("full_name", ""),
                "profile_pic_url": str(u.get("profile_pic_url", "")),
                "is_private": u.get("is_private", False),
                "is_verified": is_verified,
                "follows_target": True,
                "followed_by_target": uid in following,
                "is_mutual": uid in following,
                "category": "verified" if is_verified else "personal"
            }

        for uid, u in following.items():
            if uid not in all_users:
                is_verified = u.get("is_verified", False)
                all_users[uid] = {
                    "id": str(u.get("pk")),
                    "username": u.get("username", ""),
                    "full_name": u.get("full_name", ""),
                    "profile_pic_url": str(u.get("profile_pic_url", "")),
                    "is_private": u.get("is_private", False),
                    "is_verified": is_verified,
                    "follows_target": False,
                    "followed_by_target": True,
                    "is_mutual": False,
                    "category": "verified" if is_verified else "personal"
                }

        connections_list = list(all_users.values())
        set_cached_connections(target_username, connections_list)
        return connections_list

    def get_categorized_connections(self, target_username):
        connections = self.get_connections(target_username)

        verified = [c for c in connections if c["category"] == "verified"]
        personal = [c for c in connections if c["category"] == "personal"]
        mutual = [c for c in connections if c["is_mutual"]]

        return {
            "verified": verified,
            "personal": personal,
            "stats": {
                "total": len(connections),
                "verified_count": len(verified),
                "personal_count": len(personal),
                "mutual_count": len(mutual)
            }
        }

    def export_report(self, target_username):
        details = self.get_profile_details(target_username)
        categorized = self.get_categorized_connections(target_username)

        report = {
            "profile": details,
            "connections": categorized
        }

        filename = os.path.join(OUTPUT_DIR, f"{target_username}_full_report.json")
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=4, ensure_ascii=False)

        return filename
