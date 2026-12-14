# shellcheck shell=bash disable=SC2034
# The variables are read by the scripts that source this file, so shellcheck must not call them unused.

# Project config for the iOS tools.
# Copy this file to ios-tools.config in the repository root and fill it in.
# It is a plain shell file: every line is a variable assignment, and comments start with #.

# The Xcode project or workspace, relative to the repository root. Set one of the two.
IOS_PROJECT="MyApp.xcodeproj"
# IOS_WORKSPACE="MyApp.xcworkspace"

# The scheme to build, and the scheme whose test action runs the unit tests (if different).
IOS_SCHEME="MyApp"
# IOS_TEST_SCHEME="MyAppTests"

# Debug by default.
# IOS_CONFIGURATION="Debug"

# A simulator name or UDID. Empty: a booted iPhone first, otherwise the first available iPhone.
# A fixed device makes runs comparable, so a team usually pins one here.
# IOS_SIMULATOR="iPhone 17"

# Where xcodebuild puts build products. The default lives outside the repository.
# IOS_DERIVED_DATA="$HOME/Library/Developer/Xcode/DerivedData/MyApp-cli"

# Warnings matching this extended regex are counted as not ours and do not fail the build check.
# Add the paths of generated code or vendored sources your project cannot fix.
# IOS_FOREIGN_WARNINGS='swift-generated-sources/@__swiftmacro_|^macro expansion @|/SourcePackages/checkouts/'

# Rules files, relative to the repository root by default.
# IOS_DIFF_RULES="$ROOT/check-diff.rules"
# IOS_LAYERS_RULES="$ROOT/layers.rules"

# Files whose added lines check-diff.sh reads, as git pathspecs separated by spaces.
# IOS_DIFF_PATHS="*.swift"
