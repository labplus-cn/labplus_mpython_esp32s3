#include "common/tusb_types.h"
#include "esp_heap_caps.h"
#include "py/nlr.h"
#include "py/mperrno.h"
#include "py/runtime.h"
#include "esp_lcd_panel_ops.h"
#include "esp_log.h"
#include <stdint.h>
#include <string.h>
#include "esp_board_manager.h"
#include "dev_display_lcd.h"


static mp_obj_t mp_lcd_init(void)
{
    // lcd_init();
    return mp_const_none; 
}
static MP_DEFINE_CONST_FUN_OBJ_0(mp_lcd_init_obj, mp_lcd_init);

static mp_obj_t mp_lcd_deinit(void)
{
    // lcd_deinit();
    return mp_obj_new_int_from_uint(0);
}
static MP_DEFINE_CONST_FUN_OBJ_0(mp_lcd_deinit_obj, mp_lcd_deinit);

static mp_obj_t mp_lcd_draw_logo(void)
{
    dev_display_lcd_handles_t *disp_handle;
    esp_board_manager_get_device_handle("display_lcd", (void **)&disp_handle);
    lcd_draw_logo(disp_handle);

    return mp_const_none; 
}
static MP_DEFINE_CONST_FUN_OBJ_0(mp_lcd_draw_logo_obj, mp_lcd_draw_logo);

static mp_obj_t mp_lcd_show(mp_obj_t buf_obj)
{
    mp_buffer_info_t bufinfo;
    mp_get_buffer_raise(buf_obj, &bufinfo, MP_BUFFER_READ);

    dev_display_lcd_handles_t *disp_handle;
    esp_board_manager_get_device_handle("display_lcd", (void **)&disp_handle);
    lcd_flush(disp_handle, bufinfo.buf);
    
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(mp_lcd_show_obj, mp_lcd_show);

// Update one rectangle from a full-screen, native-endian RGB565 framebuffer.
// The shared DMA buffer is only reused after the previous transfer finishes.
static mp_obj_t mp_lcd_show_rect(size_t n_args, const mp_obj_t *args)
{
    (void)n_args;
    mp_buffer_info_t bufinfo;
    mp_get_buffer_raise(args[0], &bufinfo, MP_BUFFER_READ);
    mp_int_t x = mp_obj_get_int(args[1]);
    mp_int_t y = mp_obj_get_int(args[2]);
    mp_int_t width = mp_obj_get_int(args[3]);
    mp_int_t height = mp_obj_get_int(args[4]);
    dev_display_lcd_handles_t *handle = NULL;
    dev_display_lcd_config_t *cfg = NULL;
    esp_board_manager_get_device_handle("display_lcd", (void **)&handle);
    if (!handle || esp_board_device_get_config_by_handle(handle, (void **)&cfg) != ESP_OK || !cfg) {
        mp_raise_ValueError(MP_ERROR_TEXT("LCD not initialized"));
    }
    if (x < 0 || y < 0 || width <= 0 || height <= 0 ||
        x >= cfg->lcd_width || y >= cfg->lcd_height ||
        width > cfg->lcd_width - x || height > cfg->lcd_height - y ||
        bufinfo.len < (size_t)cfg->lcd_width * cfg->lcd_height * 2) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid LCD rectangle or framebuffer"));
    }

    if (xSemaphoreTake(handle->dma_finish_sem, pdMS_TO_TICKS(2000)) != pdTRUE) {
        mp_raise_OSError(MP_ETIMEDOUT);
    }
    const uint8_t *src = (const uint8_t *)bufinfo.buf;
    uint8_t *dst = (uint8_t *)handle->lcd_buf;
    for (mp_int_t row = 0; row < height; ++row) {
        size_t offset = ((size_t)(y + row) * cfg->lcd_width + x) * 2;
        for (mp_int_t col = 0; col < width; ++col) {
            *dst++ = src[offset + 1];
            *dst++ = src[offset];
            offset += 2;
        }
    }
    esp_err_t ret = esp_lcd_panel_draw_bitmap(handle->panel_handle, x, y,
                                              x + width, y + height, handle->lcd_buf);
    if (ret != ESP_OK) {
        xSemaphoreGive(handle->dma_finish_sem);
        mp_raise_OSError(MP_EIO);
    }
    if (xSemaphoreTake(handle->dma_finish_sem, pdMS_TO_TICKS(2000)) != pdTRUE) {
        mp_raise_OSError(MP_ETIMEDOUT);
    }
    xSemaphoreGive(handle->dma_finish_sem);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(mp_lcd_show_rect_obj, 5, 5, mp_lcd_show_rect);

// As show_rect, but the input is a tightly packed width*height RGB565 image.
static mp_obj_t mp_lcd_show_rect_data(size_t n_args, const mp_obj_t *args)
{
    (void)n_args;
    mp_buffer_info_t bufinfo;
    mp_get_buffer_raise(args[0], &bufinfo, MP_BUFFER_READ);
    mp_int_t x = mp_obj_get_int(args[1]), y = mp_obj_get_int(args[2]);
    mp_int_t width = mp_obj_get_int(args[3]), height = mp_obj_get_int(args[4]);
    dev_display_lcd_handles_t *handle = NULL;
    dev_display_lcd_config_t *cfg = NULL;
    esp_board_manager_get_device_handle("display_lcd", (void **)&handle);
    if (!handle || esp_board_device_get_config_by_handle(handle, (void **)&cfg) != ESP_OK || !cfg) {
        mp_raise_ValueError(MP_ERROR_TEXT("LCD not initialized"));
    }
    if (x < 0 || y < 0 || width <= 0 || height <= 0 ||
        x >= cfg->lcd_width || y >= cfg->lcd_height ||
        width > cfg->lcd_width - x || height > cfg->lcd_height - y ||
        bufinfo.len < (size_t)width * height * 2) {
        mp_raise_ValueError(MP_ERROR_TEXT("invalid LCD rectangle or buffer"));
    }
    if (xSemaphoreTake(handle->dma_finish_sem, pdMS_TO_TICKS(2000)) != pdTRUE) {
        mp_raise_OSError(MP_ETIMEDOUT);
    }
    const uint8_t *src = bufinfo.buf;
    uint8_t *dst = handle->lcd_buf;
    size_t len = (size_t)width * height * 2;
    for (size_t i = 0; i < len; i += 2) {
        dst[i] = src[i + 1];
        dst[i + 1] = src[i];
    }
    esp_err_t ret = esp_lcd_panel_draw_bitmap(handle->panel_handle, x, y, x + width, y + height, dst);
    if (ret != ESP_OK) {
        xSemaphoreGive(handle->dma_finish_sem);
        mp_raise_OSError(MP_EIO);
    }
    if (xSemaphoreTake(handle->dma_finish_sem, pdMS_TO_TICKS(2000)) != pdTRUE) {
        mp_raise_OSError(MP_ETIMEDOUT);
    }
    xSemaphoreGive(handle->dma_finish_sem);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(mp_lcd_show_rect_data_obj, 5, 5, mp_lcd_show_rect_data);

static mp_obj_t mp_lcd_draw_color(mp_obj_t color)
{
    int _color = mp_obj_get_int(color);

    dev_display_lcd_handles_t *disp_handle;
    esp_board_manager_get_device_handle("display_lcd", (void **)&disp_handle);
    lcd_set_color(disp_handle, _color);
    return mp_const_none; 
}
static MP_DEFINE_CONST_FUN_OBJ_1(mp_lcd_draw_color_obj, mp_lcd_draw_color);

static const mp_rom_map_elem_t lcd_module_globals_table[] = {
    { MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_lcd) },
    { MP_ROM_QSTR(MP_QSTR___init__), MP_ROM_PTR(&mp_lcd_init_obj) },
    { MP_ROM_QSTR(MP_QSTR_init), MP_ROM_PTR(&mp_lcd_init_obj) },
    { MP_ROM_QSTR(MP_QSTR___del__), MP_ROM_PTR(&mp_lcd_deinit_obj) },
    { MP_ROM_QSTR(MP_QSTR_deinit), MP_ROM_PTR(&mp_lcd_deinit_obj) },
    { MP_ROM_QSTR(MP_QSTR_draw_logo), MP_ROM_PTR(&mp_lcd_draw_logo_obj) },
    { MP_ROM_QSTR(MP_QSTR_draw_color), MP_ROM_PTR(&mp_lcd_draw_color_obj) },
    { MP_ROM_QSTR(MP_QSTR_show), MP_ROM_PTR(&mp_lcd_show_obj) },
    { MP_ROM_QSTR(MP_QSTR_show_rect), MP_ROM_PTR(&mp_lcd_show_rect_obj) },
    { MP_ROM_QSTR(MP_QSTR_show_rect_data), MP_ROM_PTR(&mp_lcd_show_rect_data_obj) },
    { MP_ROM_QSTR(MP_QSTR_PINK), MP_ROM_INT(GUI_Pink) },
    { MP_ROM_QSTR(MP_QSTR_DEEP_PINK), MP_ROM_INT(GUI_DeepPink) },
    { MP_ROM_QSTR(MP_QSTR_PURPLE), MP_ROM_INT(GUI_Purple) },
    { MP_ROM_QSTR(MP_QSTR_BLUE), MP_ROM_INT(GUI_Blue) },
    { MP_ROM_QSTR(MP_QSTR_LIGHT_BLUE), MP_ROM_INT(GUI_LightBLue) },
    { MP_ROM_QSTR(MP_QSTR_MEDIUM_BLUE), MP_ROM_INT(GUI_MediumBlue) },
    { MP_ROM_QSTR(MP_QSTR_DARK_BLUE), MP_ROM_INT(GUI_DarkBlue) },
    { MP_ROM_QSTR(MP_QSTR_SKY_BLUE), MP_ROM_INT(GUI_SkyBlue) },
    { MP_ROM_QSTR(MP_QSTR_LIGHT_CYAN), MP_ROM_INT(GUI_LightCyan) },
    { MP_ROM_QSTR(MP_QSTR_DARK_CYAN), MP_ROM_INT(GUI_DarkCyan) },
    { MP_ROM_QSTR(MP_QSTR_GREEN), MP_ROM_INT(GUI_Green) },
    { MP_ROM_QSTR(MP_QSTR_LIGHT_GREEN), MP_ROM_INT(GUI_LightGreen) },
    { MP_ROM_QSTR(MP_QSTR_DARK_GREEN), MP_ROM_INT(GUI_DarkGreen) },
    { MP_ROM_QSTR(MP_QSTR_GREEN_YELLOW), MP_ROM_INT(GUI_GreenYellow) },
    { MP_ROM_QSTR(MP_QSTR_LIGHT_YELLOW), MP_ROM_INT(GUI_LightYellow) },
    { MP_ROM_QSTR(MP_QSTR_YELLO), MP_ROM_INT(GUI_Yellow) },
    { MP_ROM_QSTR(MP_QSTR_ORANGE), MP_ROM_INT(GUI_Orange) },
    { MP_ROM_QSTR(MP_QSTR_RED), MP_ROM_INT(GUI_Red) },
    { MP_ROM_QSTR(MP_QSTR_DARK_RED), MP_ROM_INT(GUI_DarkRed) },
    { MP_ROM_QSTR(MP_QSTR_WHITE), MP_ROM_INT(GUI_White) },
    { MP_ROM_QSTR(MP_QSTR_GRAY), MP_ROM_INT(GUI_Gray) },
    { MP_ROM_QSTR(MP_QSTR_LIGHT_GRAY), MP_ROM_INT(GUI_LightGray) },
    { MP_ROM_QSTR(MP_QSTR_DARK_GRAY), MP_ROM_INT(GUI_DarkGray) },
    { MP_ROM_QSTR(MP_QSTR_BLACK), MP_ROM_INT(GUI_Black) },
    { MP_ROM_QSTR(MP_QSTR_LIGHT_SKY_BLUE), MP_ROM_INT(GUI_LightSkyBlue) },
    { MP_ROM_QSTR(MP_QSTR_DEEP_SKY_BLUE), MP_ROM_INT(GUI_DeepSkyBlue) },
    { MP_ROM_QSTR(MP_QSTR_CYAN), MP_ROM_INT(GUI_Cyan) },
    { MP_ROM_QSTR(MP_QSTR_SPRING_GREEN), MP_ROM_INT(GUI_SpringGreen) },
    { MP_ROM_QSTR(MP_QSTR_GOLD), MP_ROM_INT(GUI_Gold) },
    { MP_ROM_QSTR(MP_QSTR_DARK_ORANGE), MP_ROM_INT(GUI_DarkOrange) },
    { MP_ROM_QSTR(MP_QSTR_BROWN), MP_ROM_INT(GUI_Brown) },
    { MP_ROM_QSTR(MP_QSTR_HOT_PINK), MP_ROM_INT(GUI_HotPink) },
};

static MP_DEFINE_CONST_DICT(lcd_module_globals, lcd_module_globals_table);

// Define module object.
const mp_obj_module_t lcd_cmodule = {
    .base = { &mp_type_module },
    .globals = (mp_obj_dict_t *)&lcd_module_globals,
};

// Register the module to make it available in Python.
MP_REGISTER_MODULE(MP_QSTR_lcd, lcd_cmodule);
