#include "py/runtime.h"
#include "py/mperrno.h"
#include "z20_sensors.h"

static mp_obj_t tuple3(const float values[3]) {
    mp_obj_t items[3];
    for (int i = 0; i < 3; ++i) items[i] = mp_obj_new_float(values[i]);
    return mp_obj_new_tuple(3, items);
}

static mp_obj_t motion_read(void) {
    float a[3], g[3];
    esp_err_t err = z20_motion_read(a, g);
    if (err != ESP_OK) mp_raise_OSError(MP_EIO);
    mp_obj_t items[] = {tuple3(a), tuple3(g)};
    return mp_obj_new_tuple(2, items);
}
static MP_DEFINE_CONST_FUN_OBJ_0(motion_read_obj, motion_read);

static mp_obj_t magnetic_read(void) {
    float m[3];
    esp_err_t err = z20_magnetic_read(m);
    if (err != ESP_OK) mp_raise_OSError(MP_EIO);
    return tuple3(m);
}
static MP_DEFINE_CONST_FUN_OBJ_0(magnetic_read_obj, magnetic_read);

static const mp_rom_map_elem_t module_globals_table[] = {
    { MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_z20_sensors) },
    { MP_ROM_QSTR(MP_QSTR_motion), MP_ROM_PTR(&motion_read_obj) },
    { MP_ROM_QSTR(MP_QSTR_magnetic), MP_ROM_PTR(&magnetic_read_obj) },
};
static MP_DEFINE_CONST_DICT(module_globals, module_globals_table);
const mp_obj_module_t z20_sensors_module = { .base = { &mp_type_module }, .globals = (mp_obj_dict_t *)&module_globals };
MP_REGISTER_MODULE(MP_QSTR_z20_sensors, z20_sensors_module);
