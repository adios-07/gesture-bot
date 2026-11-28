"""Drive a robot with one hand in front of a webcam.

The node watches two fingertips - the thumb tip and the middle-finger tip - and
reads two things from them:

* how far apart they are  -> forward / backward speed
* the tilt of the line between them -> turning speed

For the first few seconds it only watches, to learn what your "neutral" hand
looks like. After that, every command is measured relative to that neutral
pose, so it works regardless of how big your hand looks to the camera.
"""

import time

import cv2
import mediapipe as mp
import numpy as np

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from geometry_msgs.msg import TwistStamped


# MediaPipe hand landmark indices
THUMB_TIP = 4
MIDDLE_TIP = 12

CALIBRATION_SECONDS = 3.0
MAX_LINEAR = 3.0     # clip for forward speed (m/s)
MAX_ANGULAR = 1.0    # clip for turning speed (rad/s)
ANGULAR_GAIN = 0.25  # tilt is very sensitive, so scale it down

DRAW_COLOUR = (100, 0, 250)


class GestureController(Node):
    def __init__(self):
        super().__init__('gesture_controller')
        self.publisher_ = self.create_publisher(TwistStamped, 'cmd_vel', 10)
        self.create_timer(0.1, self.timer_callback)  # 10 Hz

        # Calibration state
        self.initialised = False
        self.initial_time = time.monotonic()
        self.dist_samples = []
        self.angle_samples = []

        self.cap = cv2.VideoCapture(0)

        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands()

        self.handpts = np.zeros((2, 2), dtype=int)

    def timer_callback(self):
        # Every message starts at zero, so if no hand is visible the robot stops.
        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'base_link'

        success, img = self.cap.read()
        if not success:
            self.get_logger().warn('No frame from the webcam', throttle_duration_sec=2.0)
            self.publisher_.publish(msg)
            return

        results = self.hands.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))

        if results.multi_hand_landmarks:
            h, w, _ = img.shape
            landmarks = results.multi_hand_landmarks[0].landmark
            for idx, slot in ((THUMB_TIP, 0), (MIDDLE_TIP, 1)):
                lm = landmarks[idx]
                cx, cy = int(lm.x * w), int(lm.y * h)
                self.handpts[slot] = [cx, cy]
                cv2.circle(img, (cx, cy), 10, DRAW_COLOUR, cv2.FILLED)

            thumb, middle = self.handpts
            dist_raw = cv2.norm(thumb - middle)
            angle_deg = np.degrees(np.arctan2(middle[1] - thumb[1], middle[0] - thumb[0]))
            cv2.line(img, tuple(int(v) for v in thumb), tuple(int(v) for v in middle),
                     DRAW_COLOUR, 2)

            if not self.initialised:
                self.calibrate(dist_raw, angle_deg)
                cv2.putText(img, 'Calibrating - hold your hand still', (20, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 255), 2, cv2.LINE_AA)
            else:
                # How far is the hand from its neutral pose, in "typical wobbles"?
                speed = (dist_raw - self.mean_dist) / self.std_dist
                turn = (angle_deg - self.mean_angle) / self.std_angle * ANGULAR_GAIN

                msg.twist.linear.x = float(np.clip(speed, -MAX_LINEAR, MAX_LINEAR))
                msg.twist.angular.z = float(np.clip(turn, -MAX_ANGULAR, MAX_ANGULAR))

                cv2.putText(img, f'Speed: {msg.twist.linear.x:.2f}', (20, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2, cv2.LINE_AA)
                cv2.putText(img, f'Turn:  {msg.twist.angular.z:.2f}', (20, 90),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2, cv2.LINE_AA)

        cv2.imshow('Gesture Bot', img)
        cv2.waitKey(1)

        self.publisher_.publish(msg)

    def calibrate(self, dist_raw, angle_deg):
        """Collect samples of the neutral hand pose, then freeze the baseline."""
        self.dist_samples.append(dist_raw)
        self.angle_samples.append(angle_deg)

        if time.monotonic() - self.initial_time < CALIBRATION_SECONDS:
            return

        self.mean_dist = float(np.mean(self.dist_samples))
        self.std_dist = float(np.std(self.dist_samples))
        self.mean_angle = float(np.mean(self.angle_samples))
        self.std_angle = float(np.std(self.angle_samples))

        # A perfectly still hand would give zero spread; avoid dividing by zero.
        if self.std_dist < 1e-5:
            self.std_dist = 1.0
        if self.std_angle < 1e-5:
            self.std_angle = 1.0

        self.initialised = True
        self.get_logger().info(
            f'Calibrated: neutral distance {self.mean_dist:.1f}px, '
            f'neutral angle {self.mean_angle:.1f} deg')


def main(args=None):
    rclpy.init(args=args)
    node = GestureController()

    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.cap.release()
        cv2.destroyAllWindows()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
