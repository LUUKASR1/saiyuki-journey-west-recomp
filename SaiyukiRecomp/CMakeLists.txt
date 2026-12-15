cmake_minimum_required(VERSION 3.20)
project(PSXTitle C CXX)
set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH "Shared engine")
include("${PSXRECOMP_ROOT}/cmake/PsxTitle.cmake")
psxrecomp_add_title()
# In-game menu (recomp-ui) in Brazilian Portuguese; untranslated text stays English.
if(TARGET psx-runtime AND COMMAND recomp_target_launcher_language)
    recomp_target_launcher_language(psx-runtime "pt-BR")
endif()
# Menu colors in the game's style (loaded from assets/theme_game.ini by the
# launcher and, with --no-launcher, by the runtime for the in-game menu).
if(TARGET psx-runtime)
    add_custom_command(TARGET psx-runtime POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E make_directory "$<TARGET_FILE_DIR:psx-runtime>/assets"
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${CMAKE_CURRENT_SOURCE_DIR}/launcher_assets/theme.ini"
            "$<TARGET_FILE_DIR:psx-runtime>/assets/theme_game.ini" VERBATIM)
endif()
