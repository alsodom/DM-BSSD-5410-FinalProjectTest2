# Connect Four (Random vs Minimax + Alpha-Beta), pygame autoplay
# Built to follow your like my TIC TAC TOE

import random
import sys
import time
import pygame as pg
from pygame.locals import *
import math

# ---------------------- Global Variables ----------------------
# Current player marker: 'x' (Random) vs 'o' (AI)
XO = 'x'

# Alpha-Beta bounds
# max = +1,000,000,000
# min = -1,000,000,000
#act positively and negatively when starting the search.
MAX, MIN = 10**9, -10**9

winner = None
draw = None

# Board geometry
#number of columns
#number of rows
#cell is the pixel by pixel visually
#padding draws circles slightly smaller then cell square so edged dont touch

COLS = 7
ROWS = 6
CELL = 80                   # pixels per cell
PADDING = 20
width = COLS * CELL
height = ROWS * CELL

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BOARD_BLUE = (28, 97, 168)
EMPTY_COLOR = (220, 220, 220)
X_COLOR = (235, 64, 52)     # red discs
O_COLOR = (248, 208, 48)    # yellow discs
TEXT_COLOR = (255, 255, 255)

# pygame
fps = 30  #frames per second
CLOCK = None  #clock object  to prevent CPU usage getting high
screen = None  #games main window surface for messages, board, background
font_small = None #used font
font_big = None

# Match counters
#used to keep track of wins for autoplays which is printed in summary
ran = 0      # Random wins
mmx = 0      # Minimax wins
draws = 0

# Board state: board[r][c] = None | 'x' | 'o'
##builds the grid and stores them
board = [[None] * COLS for _ in range(ROWS)]

# Search controls
#used for minimax to look searches ahead
SEARCH_DEPTH = 5   # tune if needed for speed for example increase smarter but much slower
mmtimes = 0        # node counter for debugging used for minimax

# ---------------------- Helpers ----------------------

#match counters
#ran =random player winds
#minimax AI number of wins
#draws = nnumber of games that ened in draw
def games_played():
    return ran + mmx + draws

#prints the summary of the games played then exit out
def print_results_and_exit():
    print(f"Results after {games_played()} games -> Draws: {draws}, Minimax: {mmx}, Random: {ran}")
    pg.quit()
    sys.exit()

#telling the function AI and random player which columns are legal moves
#lets say COLS = 7 then it would have to check column 0 through 6
def valid_moves():
    """Return list of columns that are not full."""
    return [c for c in range(COLS) if board[0][c] is None]

#coordinate the dropping piece in the right column
#and letting the computer know if the column is full or not
def drop_piece(col, piece):
    """Drop a piece into column; return (row, col) """
    if board[0][col] is not None:
        return None
    for r in range(ROWS-1, -1, -1):
        if board[r][col] is None:
            board[r][col] = piece
            return (r, col)
    return None

#removing the top most piece from the place
def undo_piece(col):
    """Remove topmost piece from column (for search)."""
    for r in range(ROWS):
        if board[r][col] is not None:
            board[r][col] = None
            return

#temporary board or real game board check also to see if board spaces/board full
def board_full(b=None):
    bb = b if b is not None else board
    return all(bb[0][c] is not None for c in range(COLS))

# ---------------------- Win/Draw Check ----------------------
#counts to see homany same colored disks are in the same line
#r and c starrting position dr, dc direction to move
#who is either x or o
def check_direction(r, c, dr, dc, who):
    """Count consecutive discs for 'who' starting at (r,c) moving (dr,dc)."""
    cnt = 0
    rr, cc = r, c
    while 0 <= rr < ROWS and 0 <= cc < COLS and board[rr][cc] == who:
        cnt += 1
        rr += dr
        cc += dc
    return cnt

#scanning the board to see who has won
def has_won(who):
    # horizontal, vertical, diagonals
    for r in range(ROWS):
        for c in range(COLS):
            if board[r][c] != who:
                continue
            # 4 directions: (0,1), (1,0), (1,1), (1,-1)
            # horiziont right, vertical down, diagonal down-right and diagonal down left
            if (check_direction(r, c, 0, 1, who) >= 4 or
                check_direction(r, c, 1, 0, who) >= 4 or
                check_direction(r, c, 1, 1, who) >= 4 or
                check_direction(r, c, 1, -1, who) >= 4):
                return True
    return False

#game loop
def terminal_state():
    """Return (is_terminal, winner_char_or_None)"""
    if has_won('x'):
        return True, 'x'
    if has_won('o'):
        return True, 'o'
    if board_full():
        return True, None
    return False, None

# ---------------------- Evaluation ----------------------
#
def evaluate_position():
    """
    Heuristic for 'o' (AI). Positive means good for 'o', negative good for 'x'.
    Score 4-windows in all directions with small weights.
    """

    #return very large positive or negative score.
    if has_won('o'):
        return 10**6
    if has_won('x'):
        return -10**6

    score = 0

    def score_window(win):

        #score of a 4 cell window
        o_cnt = win.count('o')
        x_cnt = win.count('x')
        e_cnt = win.count(None)

        #if there are both in the same window then it is blocked
        #not necessary only for good potentials
        if o_cnt > 0 and x_cnt > 0:
            return 0
        if o_cnt == 3 and e_cnt == 1:
            return 100
        if o_cnt == 2 and e_cnt == 2:
            return 10
        if o_cnt == 1 and e_cnt == 3:
            return 1
        if x_cnt == 3 and e_cnt == 1:
            return -120
        if x_cnt == 2 and e_cnt == 2:
            return -12
        if x_cnt == 1 and e_cnt == 3:
            return -1
        return 0

    # center preference
    center_col = COLS // 2
    center_count = sum(1 for r in range(ROWS) if board[r][center_col] == 'o')
    score += 6 * center_count

    # horizontal
    for r in range(ROWS):
        for c in range(COLS - 3):
            win = [board[r][c+i] for i in range(4)]
            score += score_window(win)
    # vertical
    for c in range(COLS):
        for r in range(ROWS - 3):
            win = [board[r+i][c] for i in range(4)]
            score += score_window(win)
    # diag / upright
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            win = [board[r - i][c + i] for i in range(4)]
            score += score_window(win)
    # diag \ downward
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            win = [board[r + i][c + i] for i in range(4)]
            score += score_window(win)

    return score

# ---------------------- Minimax with Alpha-Beta ----------------------

#best move order for connect 4
#visually it goes 0123456
#which number 3 would be the best
#center moves being the strongest
#edge moves being the weakest

def move_order():
    """Simple move ordering: center first, then expanding outward."""
    order = [COLS // 2]
    for d in range(1, COLS):
        left = (COLS // 2) - d
        right = (COLS // 2) + d
        if 0 <= left < COLS:
            order.append(left)
        if 0 <= right < COLS:
            order.append(right)
    return order

ORDER = move_order()

def minimax(depth, maximizing, alpha, beta):
    """
    Returns (value, best_col).
    AI is 'o' (maximizing). Opponent 'x' (minimizing).
    """

    #node counter how its being evaluated
    global mmtimes
    mmtimes += 1

    #measure if someone won or board is full while return a score
    term, win_char = terminal_state()
    if term:
        if win_char == 'o':
            return 10**6 - depth, None  # subtract depth to prefer quicker wins
        if win_char == 'x':
            return -10**6 + depth, None
        return 0, None

    if depth == 0:
        return evaluate_position(), None

    legal = valid_moves()
    if not legal:
        return 0, None

    best_col = random.choice(legal)  # fallback

    if maximizing:
        value = MIN
        for c in ORDER:
            if c not in legal:
                continue
            drop_piece(c, 'o')
            val, _ = minimax(depth - 1, False, alpha, beta)
            undo_piece(c)

            if val > value:
                value = val
                best_col = c
            alpha = max(alpha, value)
            if beta <= alpha:
                break
        return value, best_col
    else:
        value = MAX
        for c in ORDER:
            if c not in legal:
                continue
            drop_piece(c, 'x')
            val, _ = minimax(depth - 1, True, alpha, beta)
            undo_piece(c)

            if val < value:
                value = val
                best_col = c
            beta = min(beta, value)
            if beta <= alpha:
                break
        return value, best_col

# ---------------------- Drawing ----------------------

#creationg of the board itself to clear screen, draw board
#drawing each cell
def draw_board():
    screen.fill(BLACK)
    # Board rectangle
    pg.draw.rect(screen, BOARD_BLUE, (0, 0, width, height))
    # Cells
    for r in range(ROWS):
        for c in range(COLS):
            #computer the pixel center of each circle
            cx = c * CELL + CELL // 2
            cy = r * CELL + CELL // 2
            #set color for each circle
            color = EMPTY_COLOR
            if board[r][c] == 'x':
                color = X_COLOR
            elif board[r][c] == 'o':
                color = O_COLOR
            pg.draw.circle(screen, color, (cx, cy), CELL // 2 - PADDING)
    draw_status()

#getting the global counters
def draw_status():
    global ran, mmx, draws
    #height of the lower status box
    status_h = 60
    #drawing of black rectange on the bottom for the status bar
    pg.draw.rect(screen, BLACK, (0, height, width, status_h))

    #if no winner and no draw show whose turn it is
    if winner is None and not draw:
        msg = f"{XO.upper()}'s Turn"
    else:
        if draw:
            msg = "Game Draw!"
        else:
            msg = f"{winner.upper()} won!"
    text = font_small.render(msg, True, TEXT_COLOR)
    screen.blit(text, (10, height + 18))

    #build score message board
    score_msg = f"Played: {games_played()} | Draws: {draws} | Minimax(o): {mmx} | Random(x): {ran}"
    text2 = font_small.render(score_msg, True, TEXT_COLOR)
    screen.blit(text2, (10, height + 18 + 24))
    pg.display.update()

#initialize py game and the clock for timing
def init_pygame():
    global CLOCK, screen, font_small, font_big
    #pygame subsystems
    pg.init()
    #create game clock
    CLOCK = pg.time.Clock()
    #screen height
    screen_h = height + 60
    # Add a small margin on the sides if you want; width is fine
    #create pygame window
    screen = pg.display.set_mode((width, screen_h))
    pg.display.set_caption("Connect Four: Random (x) vs Minimax+AlphaBeta (o)")
    #creates fonts
    font_small = pg.font.Font(None, 28)
    font_big = pg.font.Font(None, 48)

# ---------------------- Game Flow ----------------------

#sets global variables
def check_win_and_update():
    """Set global winner/draw and update counters once per terminal."""
    global winner, draw, ran, mmx, draws
    term, who = terminal_state()
    if term:
        if who is None:
            draw = True
            draws += 1
        else:
            winner = who
            if winner == 'x':
                ran += 1
            else:
                mmx += 1
        return True
    return False

def draw_move(col):
    """Drop current XO into col and toggle player ."""
    global XO
    placed = drop_piece(col, XO)
    #true if move was good and false if the move was not illegal like full column
    if placed is None:
        return False
    XO = 'o' if XO == 'x' else 'x'
    return True

#random move function
def random_move():
    legal = valid_moves()
    if not legal:
        return
    col = random.choice(legal)
    draw_move(col)
    draw_board()




#added new portion on bottom
#AI o turn and runs the minimax + alpha beta search
#to choose the best column
#drops piece and redraws the board
TEMPERATURE = 60.0 # for softmove move selection low almost chooses best move high act more random
NEAR_DELTA = 20.0  # how close the move minimax score must be to move best move
OPENING_PLIES = 2  #determinig how many early moves of 0 for probbablity for first 2 moves
opening_ply_counter = 0  #keeps track of opening 0 moves made in the game
WEAK_DEPTH_X = 4 #used for weak minimax player




#analyzes column score and chooses one more randomly move but with probabilies weighted
#by how strong each move is
#smarter random
#strong moves have higher probability
#weak moves have tiny probability
#softmax sampling used in AI, reinforcemtn learning and ANN
def softmax_pick(candidates):
    #get highest score in candidate list
    m = max(v for _, v in candidates)
    #compute exponeentials to turn score into soft probabilities
    exps = [math.exp((v - m)/max(1.0, TEMPERATURE)) for _, v in candidates]
    #compute the total of all weights
    total = sum(exps)
    #pick a random point in weight space
    r = random.random() * total
    #go through weights until pass the random number
    acc = 0.0
    #accumulates weights until random number fits into weight bucket#
    #buck of space that is proportional to how good move is

    for (col, v), e in zip(candidates, exps):
        acc += e
        if r <= acc:
            return col
    return candidates[-1][0]


#for player X
#weaker than original minimax 0
def minimax_weak_x(depth, maximizing, alpha, beta):
    term, who = terminal_state()
    if term:
        #if 0 wins - depth to prefer fast wins for 0
        if who == 'o': return 10**6 - depth, None
        #if x wins bad for 0 depth term prefers slower losses for 0 and faster wins for x
        if who == 'x': return -10**6 + depth, None
        return 0, None
    #depth cutoff return heurisitc positive good for 0 andnegative goood for x
    if depth == 0:
        return evaluate_position(), None
    #checking if legal move
    legal = valid_moves()
    if not legal: return 0, None
    #inializingto random legal move fall back
    best_col = random.choice(legal)
    #stops if its 0 turn inside minimax
    #o is maximizng player good posisteions 0 have large positive scores
    #bad positions for o have large negative scores
    if maximizing:
        value = MIN
        #loop through every legal move
        for c in legal:
            #finds lowest empty row in columns
            drop_piece(c, 'o')
            #recurse into next player perspective
            #depth-1 do more into the tree
            #minmizing logic
            val, _ = minimax_weak_x(depth-1, False, alpha, beta)
            undo_piece(c)
            if val > value:
                value, best_col = val, c
            alpha = max(alpha, value)
            if beta <= alpha: break
        return value, best_col
    else:
        value = MAX
        for c in legal:
            drop_piece(c, 'x')
            val, _ = minimax_weak_x(depth-1, True, alpha, beta)
            #undo move of scratch board to find next possible move for minimax
            undo_piece(c)
            if val < value:
                #algorith for next best move and keep
                value, best_col = val, c
                #best lowest score minimziging the player can force so far  to make beta shring
            beta = min(beta, value)
            #stop searching so the player would never choose the branch
            #alpha  = 0 best score
            #beta x best guarnteed defense
            if beta <= alpha: break
            #return final result
        return value, best_col

#how used to be random but now computer chooses its move which is player X
#uses weak minimax searc
def computer_move_x():
    if XO != 'x': return
    _, col = minimax_weak_x(WEAK_DEPTH_X, False, MIN, MAX)
    if col is None: return
    draw_move(col)
    draw_board()


#better than having the program open at same column all the time usally the center
#strong minmax and randomized weight for opeing move for first few plies of game
def opening_column_for_o():
    choices = [(COLS//2, 0.55), (COLS//2 - 1, 0.20), (COLS//2 + 1, 0.20),
               (COLS//2 - 2, 0.03), (COLS//2 + 2, 0.02)]
    r = random.random()
    acc = 0.0
    for col, p in choices:
        if 0 <= col < COLS:
            #accumulate probabiites and choose the column
            acc += p
            if r <= acc: return col
    return COLS//2


#Function for AI for player o
def computer_move():
    #reset node counter and use global counter
    global mmtimes, opening_ply_counter
    mmtimes = 0
    #only act if o player turn
    if XO != 'o':
        return

    #preventing 0 from always opening up in center
    if opening_ply_counter < OPENING_PLIES:
        col = opening_column_for_o()
        if col in valid_moves():
            opening_ply_counter += 1
            draw_move(col)
            draw_board()
            return
    legal = valid_moves()
    if not legal: return
    scored = []
    for c in ORDER:
        if c not in legal: continue
        drop_piece(c, 'o')
        v, _ = minimax(SEARCH_DEPTH, False, MIN, MAX)
        undo_piece(c)
        scored.append((c, v))
    best_val = max(v for _, v in scored)
    near = [(c, v) for (c, v) in scored if best_val - v <= NEAR_DELTA]
    col = softmax_pick(near)
    draw_move(col)
    draw_board()

#prepares the board for a new game
def reset_game():
    global board, winner, draw, XO
    global opening_ply_counter
    time.sleep(0.3)

    #set the starting player
    XO = 'x'
    #
    draw = False
    winner = None
    opening_ply_counter = 0
    #clear the board and empties it
    for r in range(ROWS):
        for c in range(COLS):
            board[r][c] = None
    draw_board()

#initilaize pygame and darw the bard to run the game
def run_game():
    init_pygame()
    draw_board()
    while True:
        for event in pg.event.get():
            if event.type == QUIT:
                print_results_and_exit()
            elif event.type == MOUSEBUTTONUP:
                print_results_and_exit()

        time.sleep(0.05)
#continue unto the game is finished
        if not (winner or draw):
            # Random (x) turn
            if XO == 'x':
                computer_move_x()
                if check_win_and_update():
                    pass
            # AI (o) turn
            if not (winner or draw) and XO == 'o':
                computer_move()
                if check_win_and_update():
                    pass
        #epochs of how many times the game is played
        if (winner or draw):
            if games_played() >= 200:
                print_results_and_exit()
            reset_game()

        pg.display.update()
        CLOCK.tick(fps)
