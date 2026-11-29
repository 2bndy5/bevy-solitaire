plugins {
    id("com.android.application")
}

// The app's version comes from the game's `Cargo.toml`, so the two never disagree.
val cargoVersion = file("../../Cargo.toml").readLines()
    .first { it.startsWith("version") }
    .substringAfter('"')
    .substringBefore('"')
// Android needs a whole number that grows with each version: 1.2.3 is 10203.
val cargoVersionCode = cargoVersion.split('.').map { it.toInt() }
    .fold(0) { code, part -> code * 100 + part }

android {
    namespace = "io.github.twobndy5.solitaire"
    compileSdk = 36

    defaultConfig {
        applicationId = "io.github.twobndy5.solitaire"
        // Vulkan (which Bevy renders with) is dependable from Android 8.
        minSdk = 26
        targetSdk = 36
        versionCode = cargoVersionCode
        versionName = cargoVersion
        // Only 64-bit ARM: the native library is built for it alone (see the release workflow).
        ndk {
            abiFilters += "arm64-v8a"
        }
    }

    // The release signing key, when the build is given one (see the release workflow):
    // ANDROID_KEYSTORE_PATH, ANDROID_KEYSTORE_PASSWORD, ANDROID_KEY_ALIAS and
    // ANDROID_KEY_PASSWORD.
    val keystorePath = System.getenv("ANDROID_KEYSTORE_PATH")
    signingConfigs {
        if (keystorePath != null) {
            create("release") {
                storeFile = file(keystorePath)
                storePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("ANDROID_KEY_ALIAS")
                keyPassword = System.getenv("ANDROID_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            // Without a release key (a local build, or a pull request from a fork), sign with the
            // debug key, so the APK still installs. Updates only install over an APK signed with
            // the same key.
            signingConfig = signingConfigs.findByName("release")
                ?: signingConfigs.getByName("debug")
        }
    }

    sourceSets {
        getByName("main") {
            // The game's assets, read by Bevy straight from the APK.
            assets.directories.add("../../assets")
            // The Rust library, built by `cargo ndk` into this folder.
            jniLibs.directories.add("src/main/jniLibs")
        }
    }

    packaging {
        jniLibs {
            // Compress the (large) Rust library in the APK; it is unpacked when installed.
            useLegacyPackaging = true
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation("androidx.appcompat:appcompat:1.7.1")
    implementation("androidx.core:core:1.16.0")
    // Must match the version `android-activity` (Bevy's Android glue) supports.
    implementation("androidx.games:games-activity:4.4.0")
}
