import sys, pygame, random, os, math
from pygame.locals import *

# Initialization
pygame.init()
pygame.mixer.init()
pygame.mixer.set_num_channels(32)
screen = pygame.display.set_mode((800, 600))
clock = pygame.time.Clock()
font = pygame.font.Font(None, 36)
pygame.display.set_caption("Dragonair Gang favorite game")

# Const
WIDTH = 800
HEIGHT = 600

# BGM and SFX
pygame.mixer.music.load('assets/Loonboon.mp3')
quack = pygame.mixer.Sound('assets/quack.mp3')
tada = pygame.mixer.Sound('assets/tada.mp3')
sparkle = pygame.mixer.Sound('assets/goldsound.mp3')
pygame.mixer.music.play(-1, 0.0)

# Background
bg_img = pygame.image.load('assets/landscape.jpg')
bg_img = pygame.transform.scale(bg_img, (WIDTH, HEIGHT))

# Dim bg (during pause)
overlay = pygame.Surface((WIDTH, HEIGHT))
overlay.fill((0, 0, 0))
overlay.set_alpha(128)

# Duck sprites
duck_img = pygame.image.load('assets/duck.png').convert_alpha()
duck_img = pygame.transform.scale(duck_img, (64, 64))
gold_duck_img = pygame.image.load('assets/gold_duck.png').convert_alpha()
gold_duck_img = pygame.transform.scale(gold_duck_img, (64, 64))
left_duck = pygame.transform.flip(duck_img, True, False)
left_gold_duck = pygame.transform.flip(gold_duck_img, True, False)

# Color changer
def change_color(image, color):
    colored_image = image.copy()
    colored_image.fill(color, special_flags=pygame.BLEND_RGBA_MULT)
    return colored_image

# Crosshair related stuffs
cross = pygame.image.load('assets/crosshair.png').convert_alpha()
red_cross = change_color(cross, (255, 0, 0))
green_cross = change_color(cross, (0, 255, 0))
yellow_cross = change_color(cross, (255, 255, 0))
current_cross = green_cross
flash_timer = 0

# Game Variables
score = 0
hit = 0
gold_hit = 0
miss = 0

duck_group = pygame.sprite.Group()
spawn_event = pygame.USEREVENT + 1
pygame.time.set_timer(spawn_event, 1500) 

# Timer
start = 0
timer = 60
pause_start_time = 0

# Pause related stuffs
paused = False
font_large = pygame.font.SysFont("Arial", 48, bold=True)
font_small = pygame.font.SysFont("Arial", 32)

continue_rect = pygame.Rect(WIDTH//2 - 100, HEIGHT//2 - 60, 200, 50)
end_game_rect = pygame.Rect(WIDTH//2 - 100, HEIGHT//2 + 10, 200, 50)

# Duck class
class Duck(pygame.sprite.Sprite):
    def __init__(self, gold=False):
        super().__init__()
        if gold:
            # Gold duck stat
            self.gold = True
            self.image = gold_duck_img
            self.rect = self.image.get_rect()
            self.value = 5
            self.span = 1500
            self.speed = 5
            angle = random.uniform(0, 2 * math.pi)
            self.vx = math.cos(angle) * self.speed 
            self.vy = math.sin(angle) * self.speed
            self.set_direction_image()
            self.channel = None # Potential slot for gold duck sfx
        else:
            # Normal duck stat
            self.gold = False
            self.image = duck_img
            self.rect = self.image.get_rect()
            self.value = 1
            self.span = 3000 
            self.speed = 3
            angle = random.uniform(0, 2 * math.pi)
            self.vx = math.cos(angle) * self.speed 
            self.vy = math.sin(angle) * self.speed 
            self.set_direction_image()
        
        self.rect = self.image.get_rect()
        self.rect.x = random.randint(50, WIDTH - 50)
        self.rect.y = random.randint(50, HEIGHT - 50)
        self.spawn_time = pygame.time.get_ticks()

        if self.gold:
            self.channel = pygame.mixer.find_channel()
            if self.channel:
                self.channel.play(sparkle)

    # Set direction of the image based on its moving direction
    def set_direction_image(self):
        if self.vx > 0:
            self.image = gold_duck_img if self.gold else duck_img
        else:
            self.image = left_gold_duck if self.gold else left_duck
        

    def update(self):
        # Movement
        self.rect.x += self.vx
        self.rect.y += self.vy

        # Wall bounce 
        if self.rect.left <= 0:
            self.vx *= -1 # Reverse horizontal direction
            self.set_direction_image()
        elif self.rect.right >= WIDTH:
            self.rect.right = WIDTH # Fix wall jittering
            self.vx *= -1 
            self.set_direction_image()
        if self.rect.top <= 0:
            self.rect.top = 0 
            self.vy *= -1 # Reverse vertical direction
        elif self.rect.bottom >= HEIGHT:
            self.rect.bottom = HEIGHT 
            self.vy *= -1
        
        # Duck bounce
        global duck_group
        for other in duck_group:
            if other != self and self.rect.colliderect(other.rect):
                self.vx, other.vx = other.vx, self.vx
                self.vy, other.vy = other.vy, self.vy
                
                # Nudge them apart slightly to prevent getting "stuck" 
                self.rect.x += self.vx
                self.rect.y += self.vy

                self.set_direction_image()
                other.set_direction_image()

        if paused:
            global start
            start += clock.get_time()
        
        # Check if the duck has been on screen too long
        current_time = pygame.time.get_ticks()
        if current_time - self.spawn_time > self.span:
            global miss
            self.kill() 
            miss += 1 # Miss due to ducks flying away

    def kill(self):
        if self.gold and self.channel:
            self.channel.stop()
        super().kill()

# Reset game stat
def reset_stat():
    global score, hit, gold_hit, miss, start
    score = 0
    hit = 0
    gold_hit = 0
    miss = 0
    start = pygame.time.get_ticks()
    duck_group.empty() 

# Game over screen
def draw_game_over():
    title_font = pygame.font.SysFont("Arial", 64, bold=True)
    stat_font = pygame.font.SysFont("Arial", 32)
    
    texts = [
        title_font.render("GAME OVER", True, (0, 255, 0)),
        stat_font.render(f"Final Score: {score}", True, (0, 0, 0)),
        stat_font.render(f"Normal Hits: {hit} | Misses: {miss}", True, (0, 0, 0)),
        stat_font.render(f"Gold Hits: {gold_hit}", True, (255, 215, 0)),
    ]

    for i, text in enumerate(texts):
        screen.blit(text, (WIDTH//2 - text.get_width()//2, 100 + i * 60))

    button_rect = pygame.Rect(WIDTH//2 - 100, 400, 200, 50)
    pygame.draw.rect(screen, (0, 200, 0), button_rect)
    btn_text = stat_font.render("RETRY", True, (255, 255, 255))
    screen.blit(btn_text, (button_rect.centerx - btn_text.get_width()//2, button_rect.centery - btn_text.get_height()//2))
    
    return button_rect

# Pause menu
def draw_pause_menu():
    pygame.draw.rect(screen, (0, 200, 0), continue_rect)
    pygame.draw.rect(screen, (200, 0, 0), end_game_rect)

    cont_text = font_small.render("CONTINUE", True, (255, 255, 255))
    end_text = font_small.render("END GAME", True, (255, 255, 255))
    
    screen.blit(cont_text, (continue_rect.centerx - cont_text.get_width()//2, continue_rect.centery - 15))
    screen.blit(end_text, (end_game_rect.centerx - end_text.get_width()//2, end_game_rect.centery - 15))

# Game loop
running = True
game = True
game_started = False
while running:
    # Countdown
    if not paused and game:
        if not game_started:
            time_left = timer
        else:
            current_time = pygame.time.get_ticks()
            elapsed = (current_time - start) / 1000
            time_left = max(0, timer - elapsed)
            if time_left <= 0:
                paused = False
                game = False
                duck_group.empty()
                tada.play()
                pygame.mixer.music.stop()
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_p:
                if game:
                    if not paused:
                        paused = True
                        pause_start_time = pygame.time.get_ticks()
                    else:
                        paused = False
                        pause_duration = pygame.time.get_ticks() - pause_start_time
                        start += pause_duration
                        for duck in duck_group:
                            duck.spawn_time += pause_duration
        
        if not paused and game:
            if event.type == spawn_event:
                # Start the clock
                if not game_started:
                    start = pygame.time.get_ticks()
                    game_started = True
                
                spawn_count = random.randint(2, 5)

                for _ in range(spawn_count):
                    new_duck = Duck(gold=(random.random() < 0.1))
                    if not pygame.sprite.spritecollideany(new_duck, duck_group):
                        duck_group.add(new_duck)
                    else: 
                        pass

            if event.type == pygame.MOUSEBUTTONDOWN:
                duck_killed = False
                for duck in list(duck_group):
                    if duck.rect.collidepoint(event.pos):
                        duck_killed = True
                        quack.play()
                        duck.kill()
                        score += duck.value
                        if duck.gold == False:
                            hit += 1
                            flash_timer = pygame.time.get_ticks() + 100 
                            current_cross = red_cross
                        else:
                            gold_hit += 1
                            flash_timer = pygame.time.get_ticks() + 100 
                            current_cross = yellow_cross
                        break

                if not duck_killed:
                    miss += 1 # Miss due to bad shot
                    current_cross = green_cross

        # Pause screen
        elif paused:
            if event.type == pygame.MOUSEBUTTONDOWN:
                if continue_rect.collidepoint(event.pos):
                    paused = False
                    pygame.mouse.set_visible(False)
                    pause_duration = pygame.time.get_ticks() - pause_start_time
                    start += pause_duration
                    for duck in duck_group:
                        duck.spawn_time += pause_duration
                elif end_game_rect.collidepoint(event.pos):
                    paused = False
                    game = False 
                    duck_group.empty()
                    tada.play()
                    pygame.mixer.music.stop()

        # Game over screen
        else:
            if event.type == pygame.MOUSEBUTTONDOWN:
                retry_button = pygame.Rect(WIDTH//2 - 100, 400, 200, 50)
                if retry_button.collidepoint(event.pos):
                    reset_stat()
                    game_started = False
                    game = True
                    pygame.mixer.music.play(-1, 0.0)
    
    if not paused:
        duck_group.update()

    if pygame.time.get_ticks() > flash_timer:
        current_cross = green_cross
        flash_timer = 0

    # Drawing
    mouse_x, mouse_y = pygame.mouse.get_pos()
    screen.blit(bg_img, (0, 0))
    duck_group.draw(screen)
    if game and not paused:
        if not game_started:
            ready_surface = font.render("Waiting for ducks...", True, (0, 0, 0))
            screen.blit(ready_surface, (WIDTH // 2 - 100, HEIGHT // 2))
        else:
            score_surface = font.render(f"Score: {score}, Hit: {hit}, Gold: {gold_hit}, Miss: {miss}", True, (0, 0, 0))
            timer_surface = font.render(f"Time: {time_left:.1f}", True, (0, 0, 0))
            pause_message_surface = font.render(f"Press P to pause", True, (0, 0, 0))
            pause_message_surface.set_alpha(50)
            screen.blit(score_surface, (10, 10))
            screen.blit(timer_surface, (10, 30))
            screen.blit(pause_message_surface, (WIDTH - 200, HEIGHT - 30))
            pygame.mouse.set_visible(False) # Hide mouse during game
            screen.blit(current_cross, (mouse_x - 32, mouse_y - 32))
    elif paused:
        pygame.mouse.set_visible(True)
        screen.blit(overlay, (0, 0))
        draw_pause_menu()
    else: 
        pygame.mouse.set_visible(True)
        draw_game_over()

    pygame.display.flip()
    clock.tick(60)

pygame.mixer.music.stop()
pygame.quit()
