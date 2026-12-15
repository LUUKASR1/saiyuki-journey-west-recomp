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
# Patch da tradução: o runtime o aplica sozinho quando o jogador escolhe o disco
# original (src/saiyuki_disc.c). Gerado por tools/saiyuki_ppf.py (docs/pt-BR/COMPILAR.md).
set(SAIYUKI_PTBR_PPF "${CMAKE_CURRENT_SOURCE_DIR}/../dist/patch/Saiyuki - Journey West (PT-BR).ppf"
    CACHE FILEPATH "Patch PPF da tradução PT-BR")
if(TARGET psx-runtime AND EXISTS "${SAIYUKI_PTBR_PPF}")
    add_custom_command(TARGET psx-runtime POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${SAIYUKI_PTBR_PPF}" "$<TARGET_FILE_DIR:psx-runtime>/assets/ptbr.ppf" VERBATIM)
elseif(TARGET psx-runtime)
    message(WARNING "Patch PT-BR não encontrado (${SAIYUKI_PTBR_PPF}): o jogo só abrirá o disco já traduzido")
endif()
