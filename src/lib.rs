//! A collection of solitaire games made with Bevy.
//!
//! The game is a library so that each platform can start it its own way: the desktop and web
//! builds from `src/main.rs`, and Android from the `mobile` crate.
use bevy::prelude::*;

mod cards;
mod celebrate;
mod game;
mod games;
mod hud;
#[cfg(not(any(target_arch = "wasm32", target_os = "android")))]
mod icon;
mod layout;
mod links;
mod menu;
mod progress;
mod scene;
mod settings;
mod state;
mod stats;
mod storage;
mod table;

use celebrate::CelebratePlugin;
use hud::HudPlugin;
use menu::MenuPlugin;
use progress::ProgressPlugin;
use scene::ScenePlugin;
use settings::SettingsPlugin;
use state::GameState;
use stats::StatsPlugin;
use table::TablePlugin;

/// Builds the app and runs it until it exits.
pub fn run() {
    let mut app = App::new();
    app.add_plugins(DefaultPlugins.set(WindowPlugin {
        primary_window: Some(Window {
            title: "Solitaire".into(),
            fit_canvas_to_parent: true,
            ..default()
        }),
        ..default()
    }))
    .init_state::<GameState>()
    .add_plugins((
        SettingsPlugin,
        ScenePlugin,
        TablePlugin,
        HudPlugin,
        CelebratePlugin,
        ProgressPlugin,
        StatsPlugin,
        MenuPlugin,
    ));
    #[cfg(not(any(target_arch = "wasm32", target_os = "android")))]
    app.add_plugins(icon::IconPlugin);
    app.run();
}
