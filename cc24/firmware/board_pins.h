// CC24 clock board (rev 0.1) - ESP32-C6-MINI-1 pin map
// Generated from the KiCad schematic (cc24.kicad_sch / mcu.kicad_sch). Keep in sync when the schematic changes.
#pragma once

#include "driver/gpio.h"

// ---- Stepper drivers: 6x TMC2208, one per hand. Clock k = 1..3, motor A/B = the two shafts of one BKA30D-R5C.
//      STEP: rising edge = one microstep. DIR: level selects direction (polarity to be confirmed on the real motor).
#define PIN_C1_STEP_A   GPIO_NUM_0
#define PIN_C1_DIR_A    GPIO_NUM_1
#define PIN_C1_STEP_B   GPIO_NUM_2
#define PIN_C1_DIR_B    GPIO_NUM_3
#define PIN_C2_STEP_A   GPIO_NUM_4    // MTMS strap: only relevant for JTAG source selection when the eFuse is burnt
#define PIN_C2_DIR_A    GPIO_NUM_5    // MTDI strap: same as above
#define PIN_C2_STEP_B   GPIO_NUM_6
#define PIN_C2_DIR_B    GPIO_NUM_7
#define PIN_C3_STEP_A   GPIO_NUM_18
#define PIN_C3_DIR_A    GPIO_NUM_19
#define PIN_C3_STEP_B   GPIO_NUM_16   // U0TXD: ROM boot log toggles it while EN_N is still high (drivers disabled)
#define PIN_C3_DIR_B    GPIO_NUM_17   // U0RXD

// Shared driver enable, ACTIVE LOW (TMC2208 ENN). 10k pull-up on the board keeps all drivers off during boot.
#define PIN_DRV_EN_N    GPIO_NUM_14

// Microstepping is fixed by hardware: MS1 = MS2 = GND -> 1/8 step, interpolated to 1/256 by the driver (StealthChop).
#define DRV_MICROSTEPS          8
#define MOTOR_FULLSTEPS_PER_REV 1080   // BKA30D/VID28 class: 1/3 deg per full step (verify on the motor)
#define MOTOR_STEPS_PER_REV     (MOTOR_FULLSTEPS_PER_REV * DRV_MICROSTEPS)   // 8640

// ---- Daisy-chain bus (JST-XH 7p: 5V 5V GND GND SDA SCL SYNC)
#define PIN_I2C_SDA     GPIO_NUM_22
#define PIN_I2C_SCL     GPIO_NUM_23   // pull-ups 4.7k are DNP on the clock boards: fit them on the master only
#define PIN_SYNC_IN     GPIO_NUM_20   // 1k series + 10k pull-down: reads LOW while the previous board has not released us
#define PIN_SYNC_OUT    GPIO_NUM_21   // 100R series. Hi-Z after reset; drive LOW at start-up, HIGH once our address is assigned
#define I2C_BOOT_ADDR   0x08          // every slave starts here and only ACKs while SYNC_IN is HIGH

// ---- Misc
#define PIN_STATUS_LED  GPIO_NUM_15   // active high via 1k; 10k pull-down defines the strap level at reset
#define PIN_BOOT_BTN    GPIO_NUM_9    // BOOT button to GND, 10k pull-up (strap: HIGH = SPI boot)
// GPIO8: 10k pull-up (strap, must be HIGH for download mode). Do not use.
// GPIO12/13: USB D-/D+ (USB-Serial-JTAG: flashing + console).
