#!/usr/bin/env python3
"""Terminal Snake — arrow keys or WASD to move, Q to quit."""

import curses
import json
import random
import time
from collections import deque
from pathlib import Path

SCORES_FILE = Path(__file__).parent / "scores.json"
HEAD = "O"
BODY = "o"
FOOD = "*"
MIN_H, MIN_W = 10, 22


def load_high_score() -> int:
    try:
        return json.loads(SCORES_FILE.read_text()).get("high_score", 0)
    except Exception:
        return 0


def save_high_score(score: int) -> None:
    SCORES_FILE.write_text(json.dumps({"high_score": score}))


def move_interval(score: int) -> float:
    """Seconds between ticks. Drops 10ms every 5 points, floors at 50ms."""
    return max(0.05, 0.15 - (score // 5) * 0.01)


def spawn_food(snake: deque, h: int, w: int) -> tuple:
    occupied = set(snake)
    while True:
        pos = (random.randint(1, h - 2), random.randint(1, w - 2))
        if pos not in occupied:
            return pos


def draw(stdscr, snake, food, score, high_score):
    h, w = stdscr.getmaxyx()
    stdscr.erase()

    stdscr.attron(curses.color_pair(4))
    stdscr.border()
    stdscr.attroff(curses.color_pair(4))

    level = score // 5 + 1
    left  = f" Score: {score}  Level: {level} "
    right = f" Best: {max(score, high_score)} "
    stdscr.attron(curses.color_pair(3) | curses.A_BOLD)
    try:
        stdscr.addstr(0, 2, left[:w - 4])
        stdscr.addstr(0, w - len(right) - 1, right)
    except curses.error:
        pass
    stdscr.attroff(curses.color_pair(3) | curses.A_BOLD)

    fy, fx = food
    try:
        stdscr.addstr(fy, fx, FOOD, curses.color_pair(2) | curses.A_BOLD)
    except curses.error:
        pass

    for i, (sy, sx) in enumerate(snake):
        ch = HEAD if i == 0 else BODY
        try:
            stdscr.addstr(sy, sx, ch, curses.color_pair(1) | curses.A_BOLD)
        except curses.error:
            pass

    stdscr.refresh()


def centered(stdscr, lines):
    """Render list of (text, color_pair) centered on screen."""
    h, w = stdscr.getmaxyx()
    start_y = max(1, h // 2 - len(lines) // 2)
    for i, (text, cp) in enumerate(lines):
        if not text:
            continue
        x = max(0, w // 2 - len(text) // 2)
        try:
            stdscr.addstr(start_y + i, x, text,
                          curses.color_pair(cp) | curses.A_BOLD)
        except curses.error:
            pass


def play(stdscr, high_score: int) -> int:
    h, w = stdscr.getmaxyx()
    if h < MIN_H or w < MIN_W:
        centered(stdscr, [("Terminal too small!", 2)])
        stdscr.refresh()
        time.sleep(1.5)
        return 0

    cy, cx = h // 2, w // 2
    snake: deque = deque([(cy, cx - i) for i in range(3)])
    direction = (0, 1)
    next_dir   = direction
    food       = spawn_food(snake, h, w)
    score      = 0
    last_tick  = time.monotonic()

    draw(stdscr, snake, food, score, high_score)

    while True:
        stdscr.timeout(10)
        key = stdscr.getch()

        if key == ord('q'):
            return score
        elif key in (curses.KEY_UP,    ord('w'), ord('W')) and direction != ( 1,  0):
            next_dir = (-1,  0)
        elif key in (curses.KEY_DOWN,  ord('s'), ord('S')) and direction != (-1,  0):
            next_dir = ( 1,  0)
        elif key in (curses.KEY_LEFT,  ord('a'), ord('A')) and direction != ( 0,  1):
            next_dir = ( 0, -1)
        elif key in (curses.KEY_RIGHT, ord('d'), ord('D')) and direction != ( 0, -1):
            next_dir = ( 0,  1)

        now = time.monotonic()
        if now - last_tick < move_interval(score):
            continue
        last_tick = now

        direction = next_dir
        hy, hx    = snake[0]
        dy, dx    = direction
        ny, nx    = hy + dy, hx + dx

        if ny <= 0 or ny >= h - 1 or nx <= 0 or nx >= w - 1:
            return score
        if (ny, nx) in set(snake):
            return score

        snake.appendleft((ny, nx))
        if (ny, nx) == food:
            score += 1
            food = spawn_food(snake, h, w)
        else:
            snake.pop()

        draw(stdscr, snake, food, score, high_score)

    return score


def main(stdscr):
    curses.curs_set(0)
    stdscr.keypad(True)
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_GREEN,  -1)  # snake
    curses.init_pair(2, curses.COLOR_RED,    -1)  # food / game over
    curses.init_pair(3, curses.COLOR_YELLOW, -1)  # stats
    curses.init_pair(4, curses.COLOR_CYAN,   -1)  # chrome

    high_score = load_high_score()

    while True:
        stdscr.clear()
        centered(stdscr, [
            ("T E R M I N A L   S N A K E", 4),
            ("", 1),
            ("Arrow keys or WASD to steer", 1),
            (f"Eat {FOOD} to grow and score points", 1),
            ("Speed increases every 5 points", 1),
            ("", 1),
            (f"High score: {high_score}", 3),
            ("", 1),
            ("SPACE / ENTER to play   Q to quit", 4),
        ])
        stdscr.refresh()
        stdscr.timeout(-1)
        key = stdscr.getch()

        if key in (ord('q'), ord('Q')):
            return
        if key not in (ord(' '), 10, 13, curses.KEY_ENTER):
            continue

        score = play(stdscr, high_score)
        if score > high_score:
            high_score = score
            save_high_score(high_score)

        stdscr.clear()
        centered(stdscr, [
            ("G A M E   O V E R", 2),
            ("", 1),
            (f"Your score:  {score}", 3),
            (f"High score:  {high_score}", 3),
            ("", 1),
            ("R to play again   Q to quit", 4),
        ])
        stdscr.refresh()
        stdscr.timeout(-1)

        while True:
            key = stdscr.getch()
            if key in (ord('q'), ord('Q')):
                return
            if key in (ord('r'), ord('R'), ord(' '), 10, 13):
                break


if __name__ == "__main__":
    curses.wrapper(main)
