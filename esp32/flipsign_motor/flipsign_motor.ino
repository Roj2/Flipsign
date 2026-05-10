#define IN1 25
#define IN2 26
#define ENA 27

#define MOTOR_SPEED   200
#define MOTOR_TIMEOUT 2900

String inputBuffer = "";

void motorOpen() {
  Serial.println("[MOTOR] Opening...");
  analogWrite(ENA, MOTOR_SPEED);
  digitalWrite(IN1, HIGH);
  digitalWrite(IN2, LOW);
}

void motorClose() {
  Serial.println("[MOTOR] Closing...");
  analogWrite(ENA, MOTOR_SPEED);
  digitalWrite(IN1, LOW);
  digitalWrite(IN2, HIGH);
}

void motorStop() {
  digitalWrite(IN1, LOW);
  digitalWrite(IN2, LOW);
  analogWrite(ENA, 0);
  Serial.println("[MOTOR] Stopped");
}

void setup() {
  Serial.begin(115200);                        // USB debug
  Serial2.begin(115200, SERIAL_8N1, 16, 17);  // RPi UART RX=16 TX=17

  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(ENA, OUTPUT);
  motorStop();

  Serial.println("[ESP32] Ready");
}

void loop() {
  if (Serial2.available()) {
    String msg = Serial2.readStringUntil('\n');
    msg.trim();
    Serial.print("[CMD] Received: ");
    Serial.println(msg);

    if (msg == "OPEN") {
      motorOpen();
      delay(MOTOR_TIMEOUT);
      motorStop();
      Serial.println("[DONE] Open complete");

    } else if (msg == "CLOSE") {
      motorClose();
      delay(MOTOR_TIMEOUT);
      motorStop();
      Serial.println("[DONE] Close complete");

    } else if (msg == "STOP") {
      motorStop();

    } else if (msg == "PING") {
      Serial2.println("PONG");
      Serial.println("[PING] Replied PONG");
    }
  }
}