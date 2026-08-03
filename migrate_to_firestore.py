"""
Migration script: firestore_schema.json -> Firestore

CARA PAKAI:
1. pip install firebase-admin
2. Download service account key dari Firebase Console:
   Project Settings -> Service Accounts -> Generate new private key
   Simpan sebagai serviceAccountKey.json di folder yang sama dengan script ini
   (JANGAN commit file ini ke git — tambahkan ke .gitignore)
3. Taruh firestore_schema.json di folder yang sama
4. Jalankan: python migrate_to_firestore.py

Field yang diawali underscore (_readme, _note, dst) otomatis DIBUANG,
jadi aman ditinggal di JSON sebagai catatan buat kamu sendiri.
"""

import json
import os
import sys

import firebase_admin
from firebase_admin import credentials, firestore

SERVICE_ACCOUNT_PATH = os.environ.get("FIREBASE_SERVICE_ACCOUNT", "serviceAccountKey.json")
JSON_PATH = os.environ.get("SCHEMA_JSON_PATH", "firestore_schema.json")

# True = ikut migrate koleksi users/{uid} juga (misalnya untuk seeding
# data contoh/dummy di awal development). Kalau nanti sudah ada user asli
# yang main dan progress-nya berharga, matikan lagi ini jadi False supaya
# .set() di bawah tidak menimpa data real mereka.
MIGRATE_USERS = True


def clean(data):
	"""Buang semua key yang diawali underscore (_note, _readme, dll)."""
	if isinstance(data, dict):
		return {k: clean(v) for k, v in data.items() if not k.startswith("_")}
	if isinstance(data, list):
		return [clean(v) for v in data]
	return data


def main():
	if not os.path.exists(SERVICE_ACCOUNT_PATH):
		sys.exit(f"Service account key tidak ditemukan di: {SERVICE_ACCOUNT_PATH}")
	if not os.path.exists(JSON_PATH):
		sys.exit(f"Schema JSON tidak ditemukan di: {JSON_PATH}")

	cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
	firebase_admin.initialize_app(cred)
	db = firestore.client()

	with open(JSON_PATH, "r", encoding="utf-8") as f:
		raw = json.load(f)
	data = clean(raw)

	# --- episodes + levels (subcollection) ---
	episodes = data.get("episodes", {})
	for ep_id, ep_data in episodes.items():
		levels = ep_data.pop("levels", {})
		db.collection("episodes").document(ep_id).set(ep_data)
		print(f"episodes/{ep_id} tertulis")

		for lvl_id, lvl_data in levels.items():
			if lvl_data is None:
				continue
			(
				db.collection("episodes")
				.document(ep_id)
				.collection("levels")
				.document(lvl_id)
				.set(lvl_data)
			)
			print(f"  episodes/{ep_id}/levels/{lvl_id} tertulis")

	# --- users (opsional, default dimatikan, lihat MIGRATE_USERS di atas) ---
	if MIGRATE_USERS:
		users = data.get("users", {})
		for uid, user_data in users.items():
			db.collection("users").document(uid).set(user_data)
			print(f"users/{uid} tertulis")
	else:
		print("MIGRATE_USERS = False, koleksi 'users' dilewati.")

	print("\nSelesai.")


if __name__ == "__main__":
	main()