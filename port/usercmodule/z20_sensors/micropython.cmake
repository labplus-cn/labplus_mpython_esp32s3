add_library(z20_sensors_module INTERFACE)
target_sources(z20_sensors_module INTERFACE ${CMAKE_CURRENT_LIST_DIR}/modz20_sensors.c)
target_include_directories(z20_sensors_module INTERFACE ${MPY_PORT_DIR}/../esp-gmf/packages/esp_board_manager/boards/labplus_z20)
target_link_libraries(usermod INTERFACE z20_sensors_module)
