# Board information output
message(STATUS "Selected Board: labplus_z20")
message(STATUS "Board Path: /home/jiang/share/labplus_mpython/labplus_mpython_esp32s3/port/../esp-gmf/packages/esp_board_manager/boards/labplus_z20")

idf_component_register(
    SRC_DIRS "." "../../../esp-gmf/packages/esp_board_manager/boards/labplus_z20"
    INCLUDE_DIRS "." "../../../esp-gmf/packages/esp_board_manager/boards/labplus_z20"
    REQUIRES esp_board_manager
)

# This is equivalent to adding WHOLE_ARCHIVE option to the idf_component_register call above:
idf_component_set_property(${COMPONENT_NAME} WHOLE_ARCHIVE TRUE)
