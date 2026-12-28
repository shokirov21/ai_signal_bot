[app]
title = Nexus AI Quant Terminal
package.name = nexusquant
package.domain = org.tradingai
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
icon.filename = %(source.dir)s/aibot.png
version = 2.0
requirements = python3,kivy==2.3.1
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE
android.api = 34
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True
android.enable_androidx = True
p4a.extra_args = --no-binary charset-normalizer

[buildozer]
log_level = 2
warn_on_root = 1
