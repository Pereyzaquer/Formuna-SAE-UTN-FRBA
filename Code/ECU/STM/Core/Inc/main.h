/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.h
  * @brief          : Header for main.c file.
  *                   This file contains the common defines of the application.
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2026 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */

/* Define to prevent recursive inclusion -------------------------------------*/
#ifndef __MAIN_H
#define __MAIN_H

#ifdef __cplusplus
extern "C" {
#endif

/* Includes ------------------------------------------------------------------*/
#include "stm32f1xx_hal.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */

/* USER CODE END Includes */

/* Exported types ------------------------------------------------------------*/
/* USER CODE BEGIN ET */

/* USER CODE END ET */

/* Exported constants --------------------------------------------------------*/
/* USER CODE BEGIN EC */

/* USER CODE END EC */

/* Exported macro ------------------------------------------------------------*/
/* USER CODE BEGIN EM */

/* USER CODE END EM */

/* Exported functions prototypes ---------------------------------------------*/
void Error_Handler(void);

/* USER CODE BEGIN EFP */

/* USER CODE END EFP */

/* Private defines -----------------------------------------------------------*/
#define LED_Pin GPIO_PIN_13
#define LED_GPIO_Port GPIOC
#define SDC_OUT_Pin GPIO_PIN_11
#define SDC_OUT_GPIO_Port GPIOB
#define SDC_IN_Pin GPIO_PIN_12
#define SDC_IN_GPIO_Port GPIOB
#define SDC_IN_EXTI_IRQn EXTI15_10_IRQn
#define APPS1_OK_Pin GPIO_PIN_13
#define APPS1_OK_GPIO_Port GPIOB
#define APPS1_OK_EXTI_IRQn EXTI15_10_IRQn
#define APPS2_OK_Pin GPIO_PIN_14
#define APPS2_OK_GPIO_Port GPIOB
#define APPS2_OK_EXTI_IRQn EXTI15_10_IRQn
#define BSE_OK_Pin GPIO_PIN_15
#define BSE_OK_GPIO_Port GPIOB
#define BSE_OK_EXTI_IRQn EXTI15_10_IRQn

/* USER CODE BEGIN Private defines */

/* USER CODE END Private defines */

#ifdef __cplusplus
}
#endif

#endif /* __MAIN_H */
