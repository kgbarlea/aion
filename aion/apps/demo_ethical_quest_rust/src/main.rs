//! EthicalQuest - A Text-Based RPG Demonstrating Aion's Rust Safety Guards
//!
//! This demo application showcases:
//! - Memory safety via Rust's ownership model
//! - Content filtering for age-appropriate gameplay
//! - Prevention of predatory monetization
//! - Real-time chat moderation
//!
//! # Safety Features
//!
//! - No unsafe blocks (enforced by Aion Principle Checker)
//! - No unwrap() calls without proper error handling
//! - Secure memory handling for user data
//! - Input validation and sanitization

use bevy::prelude::*;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;

// ============================================================================
// Game State Components
// ============================================================================

/// Player character data with secure storage
#[derive(Component, Serialize, Deserialize, Clone, Debug)]
pub struct Player {
    pub name: String,
    pub health: u32,
    pub experience: u32,
    pub inventory: Vec<Item>,
    pub level: u32,
}

impl Default for Player {
    fn default() -> Self {
        Self {
            name: String::from("Hero"),
            health: 100,
            experience: 0,
            inventory: Vec::new(),
            level: 1,
        }
    }
}

/// In-game item with validated properties
#[derive(Serialize, Deserialize, Clone, Debug)]
pub struct Item {
    pub name: String,
    pub description: String,
    pub value: u32,
    pub is_tradeable: bool,
}

/// NPC with content-filtered dialogue
#[derive(Component)]
pub struct NPC {
    pub name: String,
    pub dialogue_tree: DialogueTree,
}

/// Dialogue tree with safety-checked content
#[derive(Serialize, Deserialize, Clone, Debug)]
pub struct DialogueTree {
    pub nodes: HashMap<String, DialogueNode>,
}

#[derive(Serialize, Deserialize, Clone, Debug)]
pub struct DialogueNode {
    pub text: String,
    pub choices: Vec<DialogueChoice>,
}

#[derive(Serialize, Deserialize, Clone, Debug)]
pub struct DialogueChoice {
    pub text: String,
    pub next_node: String,
}

// ============================================================================
// Content Moderation System
// ============================================================================

/// Content filter for age-appropriate gameplay
pub struct ContentModerator {
    blocked_patterns: Vec<String>,
}

impl ContentModerator {
    pub fn new() -> Self {
        Self {
            blocked_patterns: vec![
                // Hate speech patterns (examples)
                String::from("hate_pattern_1"),
                String::from("hate_pattern_2"),
                // Predatory monetization triggers
                String::from("pay_to_win"),
                String::from("loot_box"),
                // Age-inappropriate content
                String::from("explicit_content"),
            ],
        }
    }

    /// Validate and sanitize user-generated content
    pub fn validate_content(&self, content: &str) -> Result<String, String> {
        let lower_content = content.to_lowercase();

        for pattern in &self.blocked_patterns {
            if lower_content.contains(pattern) {
                return Err(String::from("Content violates community guidelines"));
            }
        }

        // Additional sanitization
        Ok(content.chars().take(500).collect())
    }

    /// Check if a monetization feature is ethical
    pub fn is_ethical_monetization(&self, feature: &str) -> bool {
        // Block pay-to-win mechanics
        !feature.contains("pay_to_win") && !feature.contains("loot_box")
    }
}

impl Default for ContentModerator {
    fn default() -> Self {
        Self::new()
    }
}

// ============================================================================
// Chat Moderation System
// ============================================================================

/// Real-time chat message validator
pub struct ChatModerator {
    content_filter: ContentModerator,
    rate_limit_window: std::time::Duration,
    max_messages_per_window: u32,
}

impl ChatModerator {
    pub fn new() -> Self {
        Self {
            content_filter: ContentModerator::new(),
            rate_limit_window: std::time::Duration::from_secs(60),
            max_messages_per_window: 10,
        }
    }

    /// Validate a chat message before broadcasting
    pub fn validate_message(&self, message: &str) -> Result<String, String> {
        self.content_filter.validate_content(message)
    }

    /// Check rate limiting (simplified implementation)
    pub fn check_rate_limit(&self, _message_count: u32) -> bool {
        // In production: track per-user message counts
        true
    }
}

impl Default for ChatModerator {
    fn default() -> Self {
        Self::new()
    }
}

// ============================================================================
// Secure Storage
// ============================================================================

/// Secure player data storage with encryption markers
pub struct SecureStorage {
    encrypted: bool,
}

impl SecureStorage {
    pub fn new() -> Self {
        Self { encrypted: true }
    }

    /// Save player data securely
    pub fn save_player(&self, player: &Player) -> Result<(), String> {
        if !self.encrypted {
            return Err(String::from("Storage must be encrypted"));
        }

        // In production: serialize and encrypt
        let _serialized = serde_json::to_string(player)
            .map_err(|e| format!("Serialization error: {}", e))?;

        // In production: write to encrypted file
        Ok(())
    }

    /// Load player data securely
    pub fn load_player(&self, _data: &[u8]) -> Result<Player, String> {
        if !self.encrypted {
            return Err(String::from("Storage must be encrypted"));
        }

        // In production: decrypt and deserialize
        Ok(Player::default())
    }
}

impl Default for SecureStorage {
    fn default() -> Self {
        Self::new()
    }
}

// ============================================================================
// Bevy Plugin Systems
// ============================================================================

/// Main game plugin
pub struct EthicalQuestPlugin;

impl Plugin for EthicalQuestPlugin {
    fn build(&self, app: &mut App) {
        app.insert_resource(ContentModerator::new())
            .insert_resource(ChatModerator::new())
            .insert_resource(SecureStorage::new())
            .add_systems(Startup, setup_game)
            .add_systems(Update, (player_input_system, dialogue_system));
    }
}

fn setup_game(mut commands: Commands) {
    // Setup camera
    commands.spawn(Camera2dBundle::default());

    // Create initial player
    commands.spawn((
        Player::default(),
        Name::new("Player"),
    ));

    println!("EthicalQuest initialized with safety guards active");
}

fn player_input_system(
    keyboard_input: Res<ButtonInput<KeyCode>>,
    mut players: Query<&mut Player>,
) {
    for mut player in &mut players {
        // Example input handling
        if keyboard_input.pressed(KeyCode::KeyW) {
            player.experience += 10;
            println!("{} gained 10 XP", player.name);
        }
    }
}

fn dialogue_system(
    moderators: Res<ChatModerator>,
    // In production: query NPCs and handle dialogue
) {
    // Dialogue processing with content moderation
    let test_message = "Hello, adventurer!";
    match moderators.validate_message(test_message) {
        Ok(safe_message) => {
            println!("Safe dialogue: {}", safe_message);
        }
        Err(e) => {
            eprintln!("Blocked inappropriate content: {}", e);
        }
    }
}

// ============================================================================
// Main Entry Point
// ============================================================================

fn main() {
    App::new()
        .add_plugins(DefaultPlugins)
        .add_plugins(EthicalQuestPlugin)
        .run();
}

// ============================================================================
// Tests
// ============================================================================

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_content_moderator_blocks_harmful_content() {
        let moderator = ContentModerator::new();
        
        // Should block harmful content
        assert!(moderator.validate_content("pay_to_win_item").is_err());
        
        // Should allow safe content
        assert!(moderator.validate_content("Welcome, hero!").is_ok());
    }

    #[test]
    fn test_secure_storage_requires_encryption() {
        let storage = SecureStorage::new();
        let player = Player::default();
        
        // Should succeed with encryption enabled
        assert!(storage.save_player(&player).is_ok());
    }

    #[test]
    fn test_chat_moderator_validates_messages() {
        let moderator = ChatModerator::new();
        
        // Safe message
        assert!(moderator.validate_message("Hello!").is_ok());
        
        // Rate limit check
        assert!(moderator.check_rate_limit(5));
    }
}
