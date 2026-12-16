"""O Unreal roda este arquivo sozinho ao abrir o projeto: cria o menu Cardinal e, na primeira vez, monta o mundo."""
import unreal

import montar_cena


def _menu():
    menus = unreal.ToolMenus.get()
    barra = menus.find_menu("LevelEditor.MainMenu")
    if not barra:
        return
    menu = barra.add_sub_menu("Cardinal", "Cardinal", "Cardinal", "Cardinal")
    for nome, rotulo, comando in (("montar", "Montar mundo", "import montar_cena, importlib; importlib.reload(montar_cena).montar()"),
                                  ("foto", "Tirar foto", "import montar_cena; montar_cena.foto()")):
        e = unreal.ToolMenuEntry(name=nome, type=unreal.MultiBlockType.MENU_ENTRY)
        e.set_label(rotulo)
        e.set_string_command(unreal.ToolMenuStringCommandType.PYTHON, "", comando)
        menu.add_menu_entry("Cardinal", e)
    menus.refresh_all_widgets()


_estado = {"espera": 60}


def _quando_abrir(_dt):
    # espera o editor terminar de abrir e de listar os arquivos
    if unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets():
        return
    _estado["espera"] -= 1
    if _estado["espera"] > 0:
        return
    unreal.unregister_slate_post_tick_callback(_estado["alca"])
    try:
        _menu()
    except Exception as e:
        unreal.log_warning(f"Cardinal: o menu não foi criado ({e}). Use 'py montar_cena.py' no Output Log.")
    if not unreal.EditorAssetLibrary.does_asset_exist(montar_cena.FASE):
        montar_cena.montar()
    else:
        montar_cena.tentar("consertar materiais", montar_cena.consertar)


_estado["alca"] = unreal.register_slate_post_tick_callback(_quando_abrir)
