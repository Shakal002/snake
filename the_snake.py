"""
Snake game core logic (OO design).

This module implements GameObject, Apple and Snake classes and a runnable
main() that integrates with a minimal pygame loop. It follows the task
specification: grid-based field, wrap-around edges, snake growth on apple
eat, self-collision reset, and drawing hooks compatible with a standard
pygame surface.

Run this file directly to play. Requires pygame.
"""

from dataclasses import dataclass
import random
import sys
from typing import List, Optional, Tuple

import pygame


# --- Configuration constants ---
SCREEN_WIDTH = 640
SCREEN_HEIGHT = 480
GRID_SIZE = 20
GRID_WIDTH = SCREEN_WIDTH // GRID_SIZE  # 32
GRID_HEIGHT = SCREEN_HEIGHT // GRID_SIZE  # 24

BOARD_BACKGROUND_COLOR = (0, 0, 0)
SNAKE_COLOR = (0, 255, 0)
APPLE_COLOR = (255, 0, 0)
FPS = 10  # movement updates per second (clock.tick)

# Direction vectors: (dx, dy) in pixels
UP = (0, -GRID_SIZE)
DOWN = (0, GRID_SIZE)
LEFT = (-GRID_SIZE, 0)
RIGHT = (GRID_SIZE, 0)


@dataclass
class GameObject:
    """
    Base class for game objects.

    Attributes:
        position: Tuple[int, int] - top-left pixel coordinates of object.
        body_color: Tuple[int, int, int] - RGB color of object.
    """
    position: Tuple[int, int]
    body_color: Tuple[int, int, int]

    def draw(self, surface: pygame.Surface) -> None:
        """
        Draw the object on the given pygame surface.

        This base version does nothing; child classes should override.
        """
        pass


class Apple(GameObject):
    """
    Apple object that occupies a single grid cell and can be randomized.
    """

    def __init__(self) -> None:
        """
        Initialize the apple with its color and random position.
        """
        # initial position set to center; then randomized
        center = ((SCREEN_WIDTH // 2), (SCREEN_HEIGHT // 2))
        super().__init__(position=center, body_color=APPLE_COLOR)
        self.randomize_position()

    def randomize_position(self) -> None:
        """
        Set a new random position for the apple aligned to the grid.
        """
        x_cell = random.randint(0, GRID_WIDTH - 1)
        y_cell = random.randint(0, GRID_HEIGHT - 1)
        self.position = (x_cell * GRID_SIZE, y_cell * GRID_SIZE)

    def draw(self, surface: pygame.Surface) -> None:
        """
        Draw the apple as a filled square of size GRID_SIZE at its position.
        """
        rect = pygame.Rect(self.position[0], self.position[1], GRID_SIZE, GRID_SIZE)
        pygame.draw.rect(surface, self.body_color, rect)


class Snake(GameObject):
    """
    Snake composed of grid-aligned segments.

    Attributes:
        length: current length in segments (int).
        positions: list of segment positions (head is positions[0]).
        direction: current movement vector (dx, dy) in pixels.
        next_direction: buffered next direction applied on update_direction().
        last: position of the last removed segment (used for erasing).
    """

    def __init__(self) -> None:
        """
        Initialize the snake in the center of the screen moving right.
        """
        center = ((SCREEN_WIDTH // 2), (SCREEN_HEIGHT // 2))
        # Align center to grid (ensure multiples of GRID_SIZE)
        center = (center[0] // GRID_SIZE * GRID_SIZE, center[1] // GRID_SIZE * GRID_SIZE)
        super().__init__(position=center, body_color=SNAKE_COLOR)
        self.length: int = 1
        self.positions: List[Tuple[int, int]] = [center]
        self.direction: Tuple[int, int] = RIGHT
        self.next_direction: Optional[Tuple[int, int]] = None
        self.last: Optional[Tuple[int, int]] = None

    def get_head_position(self) -> Tuple[int, int]:
        """
        Return the current head position.
        """
        return self.positions[0]

    def update_direction(self) -> None:
        """
        Apply buffered next_direction to current direction if it's valid.

        Prevents the snake from moving directly backwards.
        """
        if self.next_direction is None:
            return

        ndx, ndy = self.next_direction
        cdx, cdy = self.direction
        # Disallow reversing direction
        if (ndx, ndy) == (-cdx, -cdy):
            # ignore reversing command
            self.next_direction = None
            return

        self.direction = self.next_direction
        self.next_direction = None

    def set_direction(self, new_direction: Tuple[int, int]) -> None:
        """
        Buffer a new direction to be applied on the next update_direction call.
        """
        self.next_direction = new_direction

    def move(self) -> None:
        """
        Move the snake by inserting a new head based on current direction,
        wrapping around screen edges, and trimming tail if needed.
        """
        head_x, head_y = self.get_head_position()
        dx, dy = self.direction
        new_x = (head_x + dx) % SCREEN_WIDTH
        new_y = (head_y + dy) % SCREEN_HEIGHT
        new_head = (new_x, new_y)

        # Insert new head
        self.positions.insert(0, new_head)

        # If positions longer than allowed length, pop tail and store it in self.last
        if len(self.positions) > self.length:
            self.last = self.positions.pop()
        else:
            self.last = None

    def grow(self, amount: int = 1) -> None:
        """
        Increase snake length by amount (default 1). The next move will retain tail.
        """
        if amount > 0:
            self.length += amount

    def draw(self, surface: pygame.Surface) -> None:
        """
        Draw all snake segments. Also, erase last segment by filling background
        on the stored self.last coordinate if present.
        """
        # Erase last segment if present
        if self.last is not None:
            rect_last = pygame.Rect(self.last[0], self.last[1], GRID_SIZE, GRID_SIZE)
            pygame.draw.rect(surface, BOARD_BACKGROUND_COLOR, rect_last)

        # Draw segments
        for pos in self.positions:
            rect = pygame.Rect(pos[0], pos[1], GRID_SIZE, GRID_SIZE)
            pygame.draw.rect(surface, self.body_color, rect)

    def collides_with_self(self) -> bool:
        """
        Return True if the head collides with any other segment.
        """
        head = self.get_head_position()
        return head in self.positions[1:]

    def reset(self) -> None:
        """
        Reset the snake to initial state: length 1, centered position,
        and a random initial direction.
        """
        center = ((SCREEN_WIDTH // 2), (SCREEN_HEIGHT // 2))
        center = (center[0] // GRID_SIZE * GRID_SIZE, center[1] // GRID_SIZE * GRID_SIZE)
        self.length = 1
        self.positions = [center]
        self.direction = random.choice([UP, DOWN, LEFT, RIGHT])
        self.next_direction = None
        self.last = None


def handle_keys(snake: Snake) -> None:
    """
    Process pygame KEYDOWN events and set snake.next_direction accordingly.

    Arrow keys and WASD control the snake.
    """
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                snake.set_direction(UP)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                snake.set_direction(DOWN)
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                snake.set_direction(LEFT)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                snake.set_direction(RIGHT)


def main() -> None:
    """
    Main game loop: initialize pygame, create objects, and run the loop.
    """
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Snake (Изгиб Питона)")
    clock = pygame.time.Clock()

    # Create game objects
    snake = Snake()
    apple = Apple()

    # Ensure apple doesn't spawn on the snake at start
    while apple.position in snake.positions:
        apple.randomize_position()

    # Fill background initially
    screen.fill(BOARD_BACKGROUND_COLOR)
    pygame.display.update()

    while True:
        clock.tick(FPS)

        # Input
        handle_keys(snake)

        # Update direction from buffered input
        snake.update_direction()

        # Move snake
        snake.move()

        # Check apple eaten
        if snake.get_head_position() == apple.position:
            snake.grow(1)
            # Place apple in a new position not occupied by snake
            apple.randomize_position()
            attempts = 0
            while apple.position in snake.positions and attempts < 100:
                apple.randomize_position()
                attempts += 1

        # Check self-collision -> reset game
        if snake.collides_with_self():
            # Clear screen and reset objects
            screen.fill(BOARD_BACKGROUND_COLOR)
            pygame.display.update()
            snake.reset()
            apple.randomize_position()
            while apple.position in snake.positions:
                apple.randomize_position()
            continue  # skip drawing this frame to show cleared screen

        # Draw: we can draw incrementally (erase last in snake.draw)
        # but to keep visuals clean we will draw apple and snake each frame.
        # (erase background cell of last handled inside snake.draw)
        snake.draw(screen)
        apple.draw(screen)

        pygame.display.update()


if __name__ == "__main__":
    main()
