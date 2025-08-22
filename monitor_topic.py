import paho.mqtt.client as mqtt
import json
import os
import logging
import datetime
import pytz
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set timezone to China Standard Time
china_tz = pytz.timezone('Asia/Shanghai')

# Configure logging
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(levelname)s - %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S %z')
logger = logging.getLogger('topic_monitor')

# Set log handlers to use China timezone
for handler in logger.handlers:
    if not handler.formatter:
        handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', 
                                            '%Y-%m-%d %H:%M:%S %z'))
    handler.formatter.converter = lambda *args: datetime.datetime.now(china_tz).timetuple()

# RabbitMQ connection parameters
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "8.130.13.226")
RABBITMQ_USERNAME = os.getenv("RABBITMQ_USERNAME", "admin")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD", "admin20250110")
RABBITMQ_MQTT_PORT = int(os.getenv("RABBITMQ_MQTT_PORT", "8843"))

# The specific topic to monitor
TOPIC = "/msg/reply/terminal/01957eb1-c9d7-7349-89dd-e9840e67dd6d/019582c6-38b2-7e79-af70-70ad1fe2188d/douyin-channel-chrome-extension/f01031bb-4d99-4b79-b398-3ec5bfbb8733"

# Message counter
message_count = 0
last_message_time = None

# MQTT callback functions
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        logger.info(f"Connected to MQTT broker at {RABBITMQ_HOST}:{RABBITMQ_MQTT_PORT}")
        logger.info(f"Subscribing to topic: {TOPIC}")
        client.subscribe(TOPIC, qos=0)
    else:
        logger.error(f"Failed to connect to MQTT broker, return code: {rc}")

def on_message(client, userdata, msg):
    global message_count, last_message_time
    
    message_count += 1
    last_message_time = datetime.datetime.now(china_tz)
    
    try:
        # Try to parse as JSON
        payload = json.loads(msg.payload.decode())
        logger.info(f"Message #{message_count} received on topic: {msg.topic}")
        logger.info(f"Payload (JSON): {json.dumps(payload, ensure_ascii=False, indent=2)}")
    except json.JSONDecodeError:
        # If not JSON, print as string
        payload = msg.payload.decode()
        logger.info(f"Message #{message_count} received on topic: {msg.topic}")
        logger.info(f"Payload (raw): {payload}")

def on_disconnect(client, userdata, rc):
    if rc != 0:
        logger.warning(f"Unexpected disconnection from MQTT broker, return code: {rc}")
    else:
        logger.info("Disconnected from MQTT broker")

def main():
    client = mqtt.Client()
    client.username_pw_set(RABBITMQ_USERNAME, RABBITMQ_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect
    
    try:
        logger.info(f"Connecting to MQTT broker at {RABBITMQ_HOST}:{RABBITMQ_MQTT_PORT}...")
        client.connect(RABBITMQ_HOST, RABBITMQ_MQTT_PORT, 60)
        
        # Start monitoring
        logger.info(f"Starting to monitor topic: {TOPIC}")
        logger.info(f"Press Ctrl+C to stop monitoring")
        
        # Display status updates periodically
        last_count = 0
        start_time = datetime.datetime.now(china_tz)
        
        client.loop_start()
        
        try:
            while True:
                time.sleep(10)  # Status update every 10 seconds
                current_time = datetime.datetime.now(china_tz)
                elapsed = (current_time - start_time).total_seconds()
                
                if message_count == 0:
                    logger.info(f"No messages received after {elapsed:.1f} seconds of monitoring")
                else:
                    new_messages = message_count - last_count
                    if new_messages > 0:
                        logger.info(f"+{new_messages} new messages (total: {message_count})")
                    else:
                        logger.info(f"No new messages in the last 10 seconds (total: {message_count})")
                    
                    if last_message_time:
                        seconds_ago = (current_time - last_message_time).total_seconds()
                        logger.info(f"Last message received {seconds_ago:.1f} seconds ago")
                
                last_count = message_count
                
        except KeyboardInterrupt:
            logger.info("Monitoring stopped by user")
        finally:
            client.loop_stop()
            client.disconnect()
            
    except Exception as e:
        logger.error(f"Error in MQTT connection: {str(e)}")
    
    # Print summary
    if message_count > 0:
        logger.info(f"Summary: Received {message_count} messages on topic {TOPIC}")
    else:
        logger.info(f"Summary: No messages were received on topic {TOPIC}")

if __name__ == "__main__":
    main() 