//! The Android entry point: `#[bevy_main]` exports the `android_main` function that the Android
//! app's `GameActivity` calls when it starts.
use bevy::prelude::*;

#[bevy_main]
fn main() {
    bevy_solitaire::run();
}
