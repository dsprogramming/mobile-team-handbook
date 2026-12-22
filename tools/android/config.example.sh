# shellcheck shell=bash disable=SC2034
# The variables are read by the scripts that source this file, so shellcheck must not call them unused.

# Project config for the Android tools.
# Copy this file to android-tools.config in the repository root and change what differs in your project.
# It is a plain shell file: every line is a variable assignment, and comments start with #.

# The Gradle tasks of the fast gate, the ones that need no device.
ANDROID_GRADLE_TASKS="lint test assembleDebug"

# Options for every Gradle call; --offline makes the gate repeatable once the dependencies are downloaded.
# ANDROID_GRADLE_ARGS="--console=plain --offline"

# The project's own checks, run before Gradle: one command per line, from the repository root.
# ANDROID_CHECKS=(
#     "scripts/check-boundaries.sh --self-test"
#     "scripts/check-boundaries.sh"
# )

# Texts of debug-only code that must never reach the release package, such as the key of a test override.
# Add assembleDebug and assembleRelease to ANDROID_GRADLE_TASKS: the check reads both packages.
# ANDROID_DEBUG_ONLY=("debug.server.url")

# The packages, when the application module is not called app or the project has flavors.
# ANDROID_DEBUG_APKS="app/build/outputs/apk/debug"
# ANDROID_RELEASE_APKS="app/build/outputs/apk/release"

# The Gradle tasks of the tests on a device.
# ANDROID_DEVICE_TASKS="connectedDebugAndroidTest"

# Maestro: an exact version and the SHA-256 of its maestro.zip, so every computer runs the same tool.
# ANDROID_MAESTRO_VERSION="2.14.0"
# ANDROID_MAESTRO_SHA256="<the SHA-256 of maestro.zip>"
# ANDROID_MAESTRO_FLOWS="maestro/flows"

# Files the flows need, as NAME=path: the flow gets the content of the file in ${NAME}, encoded in Base64.
# ANDROID_MAESTRO_FILES=("APP_CONFIG=app/src/test/resources/config.json")
