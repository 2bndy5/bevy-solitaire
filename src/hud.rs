//! The heads-up display: an app bar along the top with the title and the home, how to play and
//! settings buttons, and (during a game) an action bar with the move count, game clock, and the
//! undo, undo all and new game buttons.
use bevy::{prelude::*, ui_widgets::Button, window::PrimaryWindow};

use crate::{
    layout::{Insets, Layout},
    menu::{BUTTON_COLOR, MenuAction, button_node, font},
    settings::{Settings, SettingsButton, StockSide},
    state::GameState,
    table::Table,
};

/// Time played on the current game.
///
/// The clock starts on the first move, pauses while the game isn't being played (on the main menu,
/// say) and stops when the game is won.
#[derive(Resource, Default)]
pub struct GameClock {
    /// Seconds played before the clock last started.
    banked: f64,
    /// When the clock last started, in seconds since the app started, if it is running.
    running_since: Option<f64>,
}

impl GameClock {
    /// A stopped clock showing `seconds` already played.
    pub fn resumed(seconds: f64) -> Self {
        Self {
            banked: seconds,
            running_since: None,
        }
    }

    /// Seconds played so far, given the current time `now`.
    pub fn elapsed(&self, now: f64) -> f64 {
        self.banked + self.running_since.map_or(0.0, |start| now - start)
    }

    fn start(&mut self, now: f64) {
        self.running_since.get_or_insert(now);
    }

    fn pause(&mut self, now: f64) {
        self.banked = self.elapsed(now);
        self.running_since = None;
    }
}

/// Formats `seconds` as `m:ss`, or `h:mm:ss` from an hour on.
pub fn format_duration(seconds: f64) -> String {
    let total = seconds.max(0.0) as u64;
    let (hours, minutes, seconds) = (total / 3600, total / 60 % 60, total % 60);
    if hours > 0 {
        format!("{hours}:{minutes:02}:{seconds:02}")
    } else {
        format!("{minutes}:{seconds:02}")
    }
}

/// What the player asked to take back.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Undo {
    /// The last move.
    Last,
    /// Every move: back to the deal.
    All,
}

/// Set when the player asks to undo; the table handles (and clears) it.
#[derive(Resource, Default)]
pub struct UndoRequested(pub Option<Undo>);

/// The text in the app bar: the app's name, and the game's while one is on the table.
#[derive(Component)]
struct AppTitle;

/// The app bar along the top of the window.
#[derive(Component)]
struct AppBar;

/// The action bar: along the bottom of portrait windows, down the left of landscape ones.
#[derive(Component)]
struct ActionBar;

/// App bar buttons only shown while a game is on the table.
#[derive(Component)]
struct InGameOnly;

#[derive(Component)]
struct MovesText;

#[derive(Component)]
struct ClockText;

/// Holds the moves and time.
#[derive(Component)]
struct StatsBox;

/// Holds the action bar's buttons.
#[derive(Component)]
struct ActionButtons;

/// Room (in UI pixels) that screens and panels leave along the top for the app bar.
pub const APP_BAR_ROOM_PX: f32 = 56.0;

/// The app's name, shown in the app bar.
const APP_NAME: &str = "Solitaire";
/// The color behind the app and action bars.
const BAR_COLOR: Color = Color::srgba(0.0, 0.0, 0.0, 0.35);

/// The app bar's title: the app's name, followed by the game's while one is on the table
/// (`game`). Short titles drop the app's name.
pub fn title(game: Option<&str>, short: bool) -> String {
    match game {
        Some(game) if short => game.to_string(),
        Some(game) => format!("{APP_NAME} - {game}"),
        None => APP_NAME.to_string(),
    }
}

/// Whether a game is on the table (being dealt, played or celebrated) in `state`.
fn in_game(state: GameState) -> bool {
    matches!(state, GameState::Deal | GameState::Play | GameState::Win)
}

/// An icon-only app bar button, tagged with `marker`.
fn icon_button(icon: &'static str, font: TextFont, marker: impl Bundle) -> impl Bundle {
    (
        button_node(UiRect::axes(Val::Px(10.0), Val::Px(6.0))),
        marker,
        children![(
            Text::new(icon),
            TextColor(Color::WHITE),
            TextLayout::no_wrap(),
            font,
        )],
    )
}

/// An action bar button: `icon` above `label`, tagged with `marker`.
fn action_button(
    icon: &'static str,
    label: &'static str,
    icon_font: TextFont,
    label_font: TextFont,
    marker: impl Bundle,
) -> impl Bundle {
    (
        Button,
        Node {
            flex_direction: FlexDirection::Column,
            align_items: AlignItems::Center,
            justify_content: JustifyContent::Center,
            min_width: Val::Px(76.0),
            row_gap: Val::Px(2.0),
            padding: UiRect::axes(Val::Px(8.0), Val::Px(6.0)),
            border_radius: BorderRadius::all(Val::Px(8.0)),
            ..default()
        },
        BackgroundColor(BUTTON_COLOR),
        marker,
        children![
            (
                Text::new(icon),
                TextColor(Color::WHITE),
                TextLayout::no_wrap(),
                icon_font,
            ),
            (
                Text::new(label),
                TextColor(Color::WHITE),
                TextLayout::no_wrap(),
                label_font,
            ),
        ],
    )
}

pub struct HudPlugin;

impl Plugin for HudPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<GameClock>()
            .init_resource::<UndoRequested>()
            .init_resource::<Insets>()
            .add_systems(Startup, spawn_bars)
            .add_systems(OnExit(GameState::Play), pause_clock)
            .add_systems(
                Update,
                (start_clock.run_if(in_state(GameState::Play)), update_stats).chain(),
            )
            .add_systems(Update, (arrange_bars, measure_bars).chain());
    }
}

fn spawn_bars(mut commands: Commands, asset_server: Res<AssetServer>) {
    let title_font = font(&asset_server, 22.0);
    let icon_font = font(&asset_server, 20.0);
    let label_font = font(&asset_server, 15.0);
    let stats_font = font(&asset_server, 17.0);
    commands.spawn((
        AppBar,
        Node {
            position_type: PositionType::Absolute,
            top: Val::Px(0.0),
            left: Val::Px(0.0),
            width: Val::Percent(100.0),
            padding: UiRect::axes(Val::Px(10.0), Val::Px(6.0)),
            align_items: AlignItems::Center,
            column_gap: Val::Px(8.0),
            ..default()
        },
        BackgroundColor(BAR_COLOR),
        // Above the main menu and other screens, below the settings panel and pop-ups.
        GlobalZIndex(2),
        children![
            icon_button(
                // embedded the FontAwesome house icon via unicode code-point
                "\u{F015}",
                icon_font.clone(),
                (MenuAction::Home, InGameOnly)
            ),
            (
                Node {
                    flex_grow: 1.0,
                    // Let the title shrink (and clip) rather than push the buttons off screen.
                    min_width: Val::Px(0.0),
                    overflow: Overflow::clip_x(),
                    padding: UiRect::horizontal(Val::Px(4.0)),
                    ..default()
                },
                children![(
                    Text::new(APP_NAME),
                    TextColor(Color::WHITE),
                    TextLayout::no_wrap(),
                    title_font,
                    AppTitle,
                )],
            ),
            icon_button(
                // embedded the FontAwesome question icon via unicode code-point
                "\u{F128}",
                icon_font.clone(),
                (MenuAction::HowToPlay, InGameOnly)
            ),
            icon_button(
                // embedded the FontAwesome cog icon via unicode code-point
                "\u{F013}",
                icon_font.clone(),
                SettingsButton
            ),
        ],
    ));
    commands.spawn((
        ActionBar,
        Node {
            position_type: PositionType::Absolute,
            padding: UiRect::all(Val::Px(8.0)),
            align_items: AlignItems::Center,
            justify_content: JustifyContent::SpaceBetween,
            column_gap: Val::Px(8.0),
            row_gap: Val::Px(8.0),
            display: Display::None,
            ..default()
        },
        BackgroundColor(BAR_COLOR),
        children![
            (
                Node {
                    flex_direction: FlexDirection::Column,
                    align_items: AlignItems::Center,
                    row_gap: Val::Px(2.0),
                    ..default()
                },
                StatsBox,
                children![
                    (
                        Text::new("Moves 0"),
                        TextColor(Color::WHITE),
                        TextLayout::no_wrap(),
                        stats_font.clone(),
                        MovesText
                    ),
                    (
                        // embedded the FontAwesome clock icon via unicode code-point
                        Text::new("\u{F017} 0:00"),
                        TextColor(Color::WHITE),
                        TextLayout::no_wrap(),
                        stats_font,
                        ClockText
                    ),
                ],
            ),
            (
                Node {
                    column_gap: Val::Px(8.0),
                    row_gap: Val::Px(8.0),
                    ..default()
                },
                ActionButtons,
                children![
                    action_button(
                        // embedded the FontAwesome undo icon via unicode code-point
                        "\u{F0E2}",
                        "Undo",
                        icon_font.clone(),
                        label_font.clone(),
                        MenuAction::Undo
                    ),
                    action_button(
                        // embedded the FontAwesome fast-backward icon via unicode code-point
                        "\u{F049}",
                        "Undo all",
                        icon_font.clone(),
                        label_font.clone(),
                        MenuAction::UndoAll
                    ),
                    action_button(
                        // embedded the FontAwesome plus icon via unicode code-point
                        "\u{F067}",
                        "New Game",
                        icon_font,
                        label_font,
                        MenuAction::NewGame
                    ),
                ],
            ),
        ],
    ));
}

/// Fits the bars to the window and the game: the title names the game being played (shortened on
/// portrait windows), the in-game buttons and the action bar show only while a game is on the
/// table, and the action bar runs along the bottom of portrait windows or down the side of
/// landscape ones that the stock is on.
#[allow(clippy::type_complexity, clippy::too_many_arguments)]
fn arrange_bars(
    window: Single<Ref<Window>, With<PrimaryWindow>>,
    state: Res<State<GameState>>,
    table: Res<Table>,
    settings: Res<Settings>,
    mut title_text: Single<&mut Text, With<AppTitle>>,
    mut in_game_only: Query<&mut Node, (With<InGameOnly>, Without<ActionBar>)>,
    mut action_bar: Single<
        &mut Node,
        (With<ActionBar>, Without<InGameOnly>, Without<ActionButtons>),
    >,
    mut buttons: Single<&mut Node, (With<ActionButtons>, Without<InGameOnly>, Without<ActionBar>)>,
) {
    if !window.is_changed() && !state.is_changed() && !table.is_changed() && !settings.is_changed()
    {
        return;
    }
    let playing = in_game(*state.get());
    let portrait = Layout::is_portrait(window.size());
    let wanted = title(playing.then(|| table.0.kind.name()), portrait);
    if title_text.0 != wanted {
        title_text.0 = wanted;
    }
    let display = if playing {
        Display::Flex
    } else {
        Display::None
    };
    for mut node in &mut in_game_only {
        node.display = display;
    }

    let bar = &mut **action_bar;
    bar.display = display;
    if portrait {
        bar.top = Val::Auto;
        bar.bottom = Val::Px(0.0);
        bar.left = Val::Px(0.0);
        bar.right = Val::Auto;
        bar.width = Val::Percent(100.0);
        bar.height = Val::Auto;
        bar.flex_direction = FlexDirection::Row;
        buttons.flex_direction = FlexDirection::Row;
    } else {
        // `measure_bars` puts its top just below the app bar. It sits on the stock's side, near
        // the piles that are clicked most.
        bar.bottom = Val::Px(0.0);
        (bar.left, bar.right) = match settings.stock_side {
            StockSide::Left => (Val::Px(0.0), Val::Auto),
            StockSide::Right => (Val::Auto, Val::Px(0.0)),
        };
        bar.width = Val::Auto;
        bar.height = Val::Auto;
        bar.flex_direction = FlexDirection::ColumnReverse;
        buttons.flex_direction = FlexDirection::Column;
    }
}

/// Records how much of the window the bars cover, in [`Insets`], and keeps the landscape action
/// bar below the app bar.
fn measure_bars(
    window: Single<&Window, With<PrimaryWindow>>,
    ui_scale: Res<UiScale>,
    app_bar: Single<&ComputedNode, With<AppBar>>,
    action_bar: Single<(&ComputedNode, &mut Node), With<ActionBar>>,
    mut insets: ResMut<Insets>,
) {
    let to_logical = 1.0 / window.scale_factor();
    let top = app_bar.size().y * to_logical;
    let (computed, mut node) = action_bar.into_inner();
    let size = computed.size() * to_logical;
    let shown = node.display != Display::None;
    let portrait = node.flex_direction == FlexDirection::Row;
    let side = if shown && !portrait { size.x } else { 0.0 };
    let on_right = node.right == Val::Px(0.0) && !portrait;
    let measured = Insets {
        top,
        left: if on_right { 0.0 } else { side },
        right: if on_right { side } else { 0.0 },
        bottom: if shown && portrait { size.y } else { 0.0 },
    };
    if *insets != measured {
        *insets = measured;
    }
    if !portrait {
        // `top` is in logical window pixels, `Val::Px` in UI pixels.
        let below_app_bar = Val::Px(top / ui_scale.0);
        if node.top != below_app_bar {
            node.top = below_app_bar;
        }
    }
}

/// Starts the clock on the game's first move (or right away, for a resumed game).
fn start_clock(table: Res<Table>, time: Res<Time>, mut clock: ResMut<GameClock>) {
    if clock.running_since.is_none() && table.0.moves > 0 {
        clock.start(time.elapsed_secs_f64());
    }
}

fn pause_clock(time: Res<Time>, mut clock: ResMut<GameClock>) {
    clock.pause(time.elapsed_secs_f64());
}

fn update_stats(
    table: Res<Table>,
    time: Res<Time>,
    clock: Res<GameClock>,
    mut moves: Single<&mut Text, (With<MovesText>, Without<ClockText>)>,
    mut clock_text: Single<&mut Text, (With<ClockText>, Without<MovesText>)>,
) {
    if table.is_changed() {
        moves.0 = format!("Moves {}", table.0.moves);
    }
    let shown = format!(
        "\u{F017} {}",
        format_duration(clock.elapsed(time.elapsed_secs_f64()))
    );
    if clock_text.0 != shown {
        clock_text.0 = shown;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn titles_name_the_game() {
        assert_eq!(title(None, false), "Solitaire");
        assert_eq!(title(None, true), "Solitaire");
        assert_eq!(title(Some("Klondike"), false), "Solitaire - Klondike");
        assert_eq!(title(Some("Klondike"), true), "Klondike");
    }

    #[test]
    fn formats_durations() {
        assert_eq!(format_duration(0.0), "0:00");
        assert_eq!(format_duration(59.9), "0:59");
        assert_eq!(format_duration(61.0), "1:01");
        assert_eq!(format_duration(3600.0 + 62.0), "1:01:02");
    }

    #[test]
    fn clock_runs_from_start_until_paused() {
        let mut clock = GameClock::default();
        assert_eq!(clock.elapsed(100.0), 0.0);
        clock.start(10.0);
        assert_eq!(clock.elapsed(25.0), 15.0);
        clock.start(20.0); // already running
        assert_eq!(clock.elapsed(25.0), 15.0);
        clock.pause(30.0);
        assert_eq!(clock.elapsed(100.0), 20.0);
        // Resuming carries on from where it left off.
        clock.start(200.0);
        assert_eq!(clock.elapsed(205.0), 25.0);

        let resumed = GameClock::resumed(61.0);
        assert_eq!(resumed.elapsed(1000.0), 61.0);
    }
}
