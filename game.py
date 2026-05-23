import pygame
import math
import sys

# Initialize Pygame
pygame.init()

# Screen dimensions - LANDSCAPE
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 600

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 100, 255)
YELLOW = (255, 255, 0)
DARK_GRAY = (50, 50, 50)
LIGHT_GRAY = (100, 100, 100)
CYAN = (0, 255, 255)
ORANGE = (255, 165, 0)
PINK = (255, 192, 203)
PURPLE = (200, 100, 255)

class Joystick:
    """Virtual joystick for touch controls"""
    def __init__(self, x, y, radius=50):
        self.center_x = x
        self.center_y = y
        self.radius = radius
        self.outer_radius = radius
        self.inner_radius = radius * 0.5
        self.stick_x = x
        self.stick_y = y
        self.touching = False
        self.touch_id = None

    def handle_touch(self, events):
        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN:
                dx = event.pos[0] - self.center_x
                dy = event.pos[1] - self.center_y
                dist = math.sqrt(dx**2 + dy**2)
                
                if dist <= self.outer_radius:
                    self.touching = True
                    self.touch_id = event.pos
                    self.update_stick_position(event.pos)

            elif event.type == pygame.MOUSEBUTTONUP:
                if self.touching:
                    self.touching = False
                    self.stick_x = self.center_x
                    self.stick_y = self.center_y
                    self.touch_id = None

            elif event.type == pygame.MOUSEMOTION:
                if self.touching:
                    self.update_stick_position(event.pos)

    def update_stick_position(self, pos):
        dx = pos[0] - self.center_x
        dy = pos[1] - self.center_y
        dist = math.sqrt(dx**2 + dy**2)
        
        if dist > self.inner_radius:
            angle = math.atan2(dy, dx)
            self.stick_x = self.center_x + self.inner_radius * math.cos(angle)
            self.stick_y = self.center_y + self.inner_radius * math.sin(angle)
        else:
            self.stick_x = pos[0]
            self.stick_y = pos[1]

    def get_input(self):
        """Returns normalized input values (-1 to 1)"""
        dx = self.stick_x - self.center_x
        dy = self.stick_y - self.center_y
        dist = math.sqrt(dx**2 + dy**2)
        
        if dist > 5 and self.touching:
            return dx / self.inner_radius, dy / self.inner_radius
        return 0, 0

    def draw(self, surface):
        # Draw outer circle
        pygame.draw.circle(surface, LIGHT_GRAY, (self.center_x, self.center_y), self.outer_radius, 3)
        # Draw inner circle
        pygame.draw.circle(surface, LIGHT_GRAY, (self.center_x, self.center_y), self.inner_radius, 2)
        # Draw stick
        pygame.draw.circle(surface, CYAN if self.touching else LIGHT_GRAY, 
                          (int(self.stick_x), int(self.stick_y)), self.inner_radius // 2)


class Player:
    """Player character"""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 40
        self.height = 60
        self.speed = 5
        self.velocity_x = 0
        self.velocity_y = 0

    def update(self, input_x, input_y):
        # Only move when joystick is being dragged
        self.velocity_x = input_x * self.speed
        self.velocity_y = input_y * self.speed
        
        self.x += self.velocity_x
        self.y += self.velocity_y
        
        # Boundaries
        if self.x < 0:
            self.x = 0
        elif self.x + self.width > SCREEN_WIDTH:
            self.x = SCREEN_WIDTH - self.width
            
        if self.y < 0:
            self.y = 0
        elif self.y + self.height > SCREEN_HEIGHT:
            self.y = SCREEN_HEIGHT - self.height

    def draw(self, surface):
        # Draw player body
        pygame.draw.rect(surface, BLUE, (self.x, self.y, self.width, self.height))
        # Draw eyes
        pygame.draw.circle(surface, WHITE, (int(self.x + 12), int(self.y + 15)), 5)
        pygame.draw.circle(surface, WHITE, (int(self.x + 28), int(self.y + 15)), 5)
        pygame.draw.circle(surface, BLACK, (int(self.x + 12), int(self.y + 15)), 3)
        pygame.draw.circle(surface, BLACK, (int(self.x + 28), int(self.y + 15)), 3)


class GrabHand:
    """Small grab hand that extends and retracts - attached to player"""
    def __init__(self, side, hand_color=PINK, finger_color=ORANGE):
        self.side = side  # "left" or "right"
        self.hand_color = hand_color
        self.finger_color = finger_color
        self.palm_radius = 8  # SMALL hand
        self.x = 0
        self.y = 0
        self.aim_angle = 0  # Direction to shoot
        self.is_shooting = False
        self.shoot_distance = 0
        self.max_shoot_distance = 120
        self.shoot_speed = 12
        self.retract_speed = 10

    def update(self, input_x, input_y, player, was_touching, is_touching):
        # Player center position
        player_center_x = player.x + player.width // 2
        player_center_y = player.y + player.height // 2
        
        # Position hand relative to player (left or right side) - CLOSER to player
        if self.side == "left":
            base_x = player_center_x - 20
        else:  # right
            base_x = player_center_x + 20
        base_y = player_center_y
        
        # If joystick is being held - aim the hand
        if is_touching:
            self.aim_angle = math.atan2(input_y, input_x)
            self.is_shooting = False
            self.shoot_distance = 0
        # If joystick was released - SHOOT!
        elif was_touching and not is_touching:
            self.is_shooting = True
        
        # Update shooting distance
        if self.is_shooting:
            self.shoot_distance += self.shoot_speed
            if self.shoot_distance >= self.max_shoot_distance:
                self.is_shooting = False
        else:
            # Retract
            if self.shoot_distance > 0:
                self.shoot_distance -= self.retract_speed
                if self.shoot_distance < 0:
                    self.shoot_distance = 0
        
        # Calculate hand position (base + aimed direction + shoot distance)
        self.x = base_x + math.cos(self.aim_angle) * self.shoot_distance
        self.y = base_y + math.sin(self.aim_angle) * self.shoot_distance

    def draw(self, surface):
        # Draw palm (main hand)
        pygame.draw.circle(surface, self.hand_color, (int(self.x), int(self.y)), self.palm_radius)
        
        # Draw small fingers (3-4 fingers for small hand)
        num_fingers = 4
        angle_step = 360 / num_fingers
        finger_length = 12
        finger_radius = 3
        
        for i in range(num_fingers):
            angle = math.radians(i * angle_step + math.degrees(self.aim_angle))
            
            # Calculate finger position
            finger_x = self.x + (self.palm_radius + finger_length) * math.cos(angle)
            finger_y = self.y + (self.palm_radius + finger_length) * math.sin(angle)
            
            # Draw finger
            pygame.draw.circle(surface, self.finger_color, (int(finger_x), int(finger_y)), finger_radius)
            
            # Draw connection from palm to finger
            pygame.draw.line(surface, self.hand_color, (int(self.x), int(self.y)), 
                            (int(finger_x), int(finger_y)), 1)


class Grabbable:
    """Object that can be grabbed"""
    def __init__(self, x, y, width=30, height=30):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.is_grabbed = False
        self.grabbed_by = None

    def draw(self, surface):
        color = YELLOW if self.is_grabbed else GREEN
        pygame.draw.rect(surface, color, (self.x, self.y, self.width, self.height))
        pygame.draw.rect(surface, WHITE, (self.x, self.y, self.width, self.height), 2)

    def check_grab(self, hand):
        """Check if hand is close enough to grab"""
        dist = math.sqrt((hand.x - (self.x + self.width//2))**2 + 
                        (hand.y - (self.y + self.height//2))**2)
        return dist < hand.palm_radius + 15 and hand.shoot_distance > 40

    def release(self):
        self.is_grabbed = False
        self.grabbed_by = None


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Poppy Playtime - Dual Grab Hands")
        self.clock = pygame.time.Clock()
        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 32)
        self.font_tiny = pygame.font.Font(None, 24)

        # Create joysticks - REALLY IN THE CORNERS NOW
        self.left_joystick = Joystick(50, SCREEN_HEIGHT - 50)  # Bottom-left corner
        self.middle_joystick = Joystick(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50)  # Bottom-middle
        self.right_joystick = Joystick(SCREEN_WIDTH - 50, SCREEN_HEIGHT - 50)  # Bottom-right corner

        # Create player
        self.player = Player(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)

        # Create two small grab hands (attached to player)
        self.grab_hand_left = GrabHand("left", hand_color=PINK, finger_color=ORANGE)
        self.grab_hand_right = GrabHand("right", hand_color=PURPLE, finger_color=CYAN)

        # Track joystick state
        self.middle_was_touching = False
        self.right_was_touching = False

        # Create grabbable objects
        self.grabbables = [
            Grabbable(200, 150),
            Grabbable(400, 300),
            Grabbable(600, 150),
            Grabbable(800, 350),
            Grabbable(1000, 200),
        ]

        self.grabbed_count = 0

    def handle_input(self):
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                return False

        # Handle joystick inputs
        self.left_joystick.handle_touch(events)
        self.middle_joystick.handle_touch(events)
        self.right_joystick.handle_touch(events)

        return True

    def update(self):
        # Get joystick inputs
        left_x, left_y = self.left_joystick.get_input()
        middle_x, middle_y = self.middle_joystick.get_input()
        right_x, right_y = self.right_joystick.get_input()

        # Update player
        self.player.update(left_x, left_y)

        # Update grab hands (pass was_touching to detect release)
        self.grab_hand_left.update(middle_x, middle_y, self.player, self.middle_was_touching, self.middle_joystick.touching)
        self.grab_hand_right.update(right_x, right_y, self.player, self.right_was_touching, self.right_joystick.touching)

        # Store joystick states for next frame
        self.middle_was_touching = self.middle_joystick.touching
        self.right_was_touching = self.right_joystick.touching

        # Check grab interactions for left hand
        for obj in self.grabbables:
            if obj.check_grab(self.grab_hand_left):
                if not obj.is_grabbed:
                    obj.is_grabbed = True
                    obj.grabbed_by = self.grab_hand_left
                    self.grabbed_count += 1
                # Move grabbed object with hand
                obj.x = self.grab_hand_left.x - obj.width // 2
                obj.y = self.grab_hand_left.y - obj.height // 2
            elif obj.is_grabbed and obj.grabbed_by == self.grab_hand_left and self.grab_hand_left.shoot_distance < 20:
                obj.release()

        # Check grab interactions for right hand
        for obj in self.grabbables:
            if obj.check_grab(self.grab_hand_right):
                if not obj.is_grabbed:
                    obj.is_grabbed = True
                    obj.grabbed_by = self.grab_hand_right
                    self.grabbed_count += 1
                # Move grabbed object with hand
                obj.x = self.grab_hand_right.x - obj.width // 2
                obj.y = self.grab_hand_right.y - obj.height // 2
            elif obj.is_grabbed and obj.grabbed_by == self.grab_hand_right and self.grab_hand_right.shoot_distance < 20:
                obj.release()

    def draw(self):
        self.screen.fill(DARK_GRAY)

        # Draw grabbable objects
        for obj in self.grabbables:
            obj.draw(self.screen)

        # Draw player
        self.player.draw(self.screen)

        # Draw grab hands
        self.grab_hand_left.draw(self.screen)
        self.grab_hand_right.draw(self.screen)

        # Draw joysticks
        self.left_joystick.draw(self.screen)
        self.middle_joystick.draw(self.screen)
        self.right_joystick.draw(self.screen)

        # Draw HUD
        self.draw_hud()

        pygame.display.flip()

    def draw_hud(self):
        # Title
        title_text = self.font_medium.render("Poppy Playtime - Dual Grab Hands", True, WHITE)
        self.screen.blit(title_text, (SCREEN_WIDTH // 2 - title_text.get_width() // 2, 20))

        # Instructions
        inst1 = self.font_small.render("Left: Move Player", True, CYAN)
        inst2 = self.font_small.render("Middle: Aim & Shoot Left Hand", True, PINK)
        inst3 = self.font_small.render("Right: Aim & Shoot Right Hand", True, PURPLE)
        grabbed_text = self.font_small.render(f"Grabbed: {self.grabbed_count}", True, YELLOW)

        self.screen.blit(inst1, (20, 60))
        self.screen.blit(inst2, (20, 100))
        self.screen.blit(inst3, (20, 140))
        self.screen.blit(grabbed_text, (SCREEN_WIDTH - 300, 60))

    def run(self):
        running = True
        while running:
            running = self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(60)

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = Game()
    game.run()
