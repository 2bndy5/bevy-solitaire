//! The window icon on desktop: the same cards-on-felt icon as the Android app and the web page's
//! favicon (`assets/icons/icon.png`, drawn by `tools/generate_decks.py`).
//!
//! On the web the page's favicon serves instead, and on Android the launcher icon; macOS shows
//! the app bundle's icon rather than the window's.
use bevy::{ecs::system::NonSendMarker, prelude::*, window::PrimaryWindow, winit::WINIT_WINDOWS};

/// The icon, built into the game so it shows before (and without) the assets folder.
const ICON_PNG: &[u8] = include_bytes!("../assets/icons/icon.png");

pub struct IconPlugin;

impl Plugin for IconPlugin {
    fn build(&self, app: &mut App) {
        app.add_systems(Update, set_window_icon);
    }
}

/// Gives the primary window its icon, once winit has made it.
///
/// winit windows can only be changed from the main thread, which `NonSendMarker` asks for.
fn set_window_icon(
    _main_thread: NonSendMarker,
    window: Single<Entity, With<PrimaryWindow>>,
    mut done: Local<bool>,
) {
    if *done {
        return;
    }
    WINIT_WINDOWS.with_borrow(|windows| {
        let Some(winit_window) = windows.get_window(*window) else {
            // Not made yet: try again next frame.
            return;
        };
        *done = true;
        match decode_icon() {
            Ok(icon) => winit_window.set_window_icon(Some(icon)),
            Err(error) => warn!("Couldn't load the window icon: {error}"),
        }
    });
}

fn decode_icon() -> Result<winit::window::Icon, String> {
    let image = image::load_from_memory_with_format(ICON_PNG, image::ImageFormat::Png)
        .map_err(|error| error.to_string())?
        .into_rgba8();
    let (width, height) = image.dimensions();
    winit::window::Icon::from_rgba(image.into_raw(), width, height)
        .map_err(|error| error.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn icon_decodes() {
        assert!(decode_icon().is_ok());
    }
}
