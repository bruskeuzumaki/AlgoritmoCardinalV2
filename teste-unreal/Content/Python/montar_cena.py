"""Monta a cena de teste de Veldrava dentro do Unreal.

Roda sozinho na primeira abertura do projeto. Depois: menu Cardinal > Montar cena de teste.
Lê os modelos de Origem/ (feitos por Fonte/gerar_cena.py) e, se achar, o lobo e o cavaleiro que você já usa no Unity.
"""
import json
import traceback
from pathlib import Path

import unreal

FASE = "/Game/Cena/Veldrava"
PASTA = "/Game/Cena"

# ------------------------------------------------------------ o que dá para mexer à vontade
SOL_ALTURA = -24.0          # graus: mais perto de 0 = sol mais baixo, sombras mais compridas
SOL_LADO = 27.7
SOL_FORCA = 8.0
NEVOA = 0.018
EXPOSICAO = -0.1
GIRO_DO_LOBO = 60.0         # se aparecerem de costas ou de lado, mude aqui e monte de novo
GIRO_DO_CAVALEIRO = 180.0
GIRO_DA_ESPADA = (-90.0, 0.0, 0.0)   # rolar, inclinar, virar: se a espada sair torta na mão

PROJETO = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
ORIGEM = PROJETO / "Origem"
ARTES = PROJETO.parent / "cliente-unity" / "Assets" / "Artes"

mel = unreal.MaterialEditingLibrary
biblio = unreal.EditorAssetLibrary
P = unreal.MaterialProperty
avisos = []


def tentar(nome, f, *a):
    """Um passo que falha vira aviso; o resto da cena continua."""
    try:
        return f(*a)
    except Exception as e:
        avisos.append(f"{nome}: {e}")
        unreal.log_warning(f"Cardinal: {nome} falhou\n{traceback.format_exc()}")


def lugar(p):
    """Metros, com Y para o norte -> centímetros do Unreal (Y invertido)."""
    return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)


# ------------------------------------------------------------ importação
def importar(arquivo, destino, opcoes=None):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=str(arquivo), destination_path=destino, automated=True, replace_existing=True, save=False).items():
        t.set_editor_property(k, v)
    if opcoes:
        t.set_editor_property("options", opcoes)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    achados = [unreal.load_asset(str(p)) for p in t.get_editor_property("imported_object_paths")]
    return [a for a in achados if a]


def da_pasta(pasta, tipo):
    """O importador só devolve o item principal; as animações ficam na pasta, e é lá que se procura."""
    return do_tipo([unreal.load_asset(str(p)) for p in biblio.list_assets(pasta, recursive=True)], tipo)


def do_tipo(assets, tipo):
    return [a for a in assets if isinstance(a, tipo)]


def opcoes_malha():
    o = unreal.FbxImportUI()
    for k, v in dict(automated_import_should_detect_type=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH,
                     import_mesh=True, import_as_skeletal=False, import_animations=False, import_materials=False, import_textures=False).items():
        o.set_editor_property(k, v)
    d = o.get_editor_property("static_mesh_import_data")
    for k, v in dict(combine_meshes=True, build_nanite=False, auto_generate_collision=False,
                     normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():
        d.set_editor_property(k, v)
    return o


def opcoes_boneco(esqueleto=None):
    o = unreal.FbxImportUI()
    so_anim = esqueleto is not None
    tipo = unreal.FBXImportType.FBXIT_ANIMATION if so_anim else unreal.FBXImportType.FBXIT_SKELETAL_MESH
    for k, v in dict(automated_import_should_detect_type=False, mesh_type_to_import=tipo, import_mesh=not so_anim, import_as_skeletal=True,
                     import_animations=True, import_materials=not so_anim, import_textures=not so_anim).items():
        o.set_editor_property(k, v)
    if so_anim:
        o.set_editor_property("skeleton", esqueleto)
    return o


# ------------------------------------------------------------ materiais
class Material:
    def __init__(self, nome):
        caminho = f"{PASTA}/Materiais/M_{nome}"
        if biblio.does_asset_exist(caminho):
            self.m = unreal.load_asset(caminho)
            mel.delete_all_material_expressions(self.m)
        else:
            self.m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(f"M_{nome}", f"{PASTA}/Materiais", unreal.Material, unreal.MaterialFactoryNew())
        self.n = 0

    def no(self, tipo, **props):
        self.n += 1
        e = mel.create_material_expression(self.m, getattr(unreal, "MaterialExpression" + tipo), -300 - 220 * (self.n % 4), 130 * self.n)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def ligar(self, de, para, entrada, saida=""):
        if not mel.connect_material_expressions(de, saida, para, entrada):
            raise RuntimeError(f"não liguei {entrada or 'entrada'}")
        return para

    def sair(self, de, prop, saida=""):
        if not mel.connect_material_property(de, saida, prop):
            raise RuntimeError(f"não liguei {prop}")

    def conta(self, tipo, a, b):
        e = self.no(tipo)
        self.ligar(a, e, "A")
        self.ligar(b, e, "B")
        return e

    def numero(self, v):
        return self.no("Constant", r=v)

    def cor(self, r, g, b):
        return self.no("Constant3Vector", constant=unreal.LinearColor(r, g, b, 1))

    def pronto(self):
        mel.recompile_material(self.m)
        return self.m


def vento(m, forca):
    """Balanço leve: a base (V = 1 no Unreal) fica parada e a ponta se move."""
    fase = m.conta("Add", m.conta("DotProduct", m.no("WorldPosition"), m.cor(.004, .0027, 0)), m.conta("Multiply", m.no("Time"), m.numero(.28)))
    seno = m.ligar(fase, m.no("Sine", period=1.0), "")
    v = m.ligar(m.no("TextureCoordinate"), m.no("ComponentMask", r=False, g=True, b=False, a=False), "")
    ponta = m.ligar(v, m.no("OneMinus"), "")
    m.sair(m.conta("Multiply", m.conta("Multiply", seno, ponta), m.cor(forca, forca * .6, 0)), P.MP_WORLD_POSITION_OFFSET)


def material_textura(nome, textura, detalhe=None):
    m = Material(nome)
    folha = nome in ("folhas", "capim", "flores")
    if folha:
        m.m.set_editor_property("two_sided", True)
        m.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    t = m.no("TextureSample", texture=textura)
    if detalhe:
        # o terreno usa uma imagem só para 160 m; o grão repetido a cada 2,5 m devolve a nitidez de perto
        g = m.no("TextureSample", texture=detalhe)
        m.ligar(m.no("TextureCoordinate", u_tiling=64.0, v_tiling=64.0), g, "UVs")
        soma = m.no("Multiply")
        m.ligar(t, soma, "A", "RGB")
        m.ligar(g, soma, "B", "RGB")
        m.sair(soma, P.MP_BASE_COLOR)
    else:
        m.sair(t, P.MP_BASE_COLOR, "RGB")
    m.sair(m.numero(.45 if nome == "ferro" else .88), P.MP_ROUGHNESS)
    m.sair(m.numero(.2), P.MP_SPECULAR)
    if nome == "ferro":
        m.sair(m.numero(.8), P.MP_METALLIC)
    if folha:
        luz = m.no("Multiply")
        m.ligar(t, luz, "A", "RGB")
        m.ligar(m.numero(.55), luz, "B")
        m.sair(luz, P.MP_SUBSURFACE_COLOR)
        tentar(f"vento em {nome}", vento, m, 2.0 if nome == "folhas" else 7.0)
    return m.pronto()


def material_luz(nome, r, g, b, forca):
    m = Material(nome)
    m.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.m.set_editor_property("two_sided", True)
    m.sair(m.conta("Multiply", m.cor(r, g, b), m.numero(forca)), P.MP_EMISSIVE_COLOR)
    return m.pronto()


def material_liso(nome, r, g, b):
    m = Material(nome)
    m.sair(m.cor(r, g, b), P.MP_BASE_COLOR)
    m.sair(m.numero(.85), P.MP_ROUGHNESS)
    return m.pronto()


# ------------------------------------------------------------ atores
def por(classe, nome, onde=None, giro=None):
    a = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(classe, onde or unreal.Vector(0, 0, 0), giro or unreal.Rotator(0, 0, 0))
    a.set_actor_label(nome)
    return a


def ajuste_de_eixos(malha, esperado):
    """O marcador diz como o Unreal trouxe os eixos e a escala do FBX; a cena toda recebe a mesma correção."""
    c = malha.get_bounds().get_editor_property("origin")
    alvo = lugar(esperado)
    escala = alvo.length() / max(c.length(), 1e-6)
    for rol in (0, 90, -90, 180):
        for giro in (0, 90, 180, -90):
            r = unreal.Rotator(roll=rol, pitch=0, yaw=giro)
            if (unreal.MathLibrary.greater_greater_vector_rotator(c, r) * escala - alvo).length() < alvo.length() * .03:
                return r, escala
    raise RuntimeError(f"o FBX chegou com eixos que eu não esperava (marcador em {c}). Me mande esta linha.")


def luz_ponto(nome, onde, cor, candelas, alcance, volume=2.0):
    a = por(unreal.PointLight, nome, lugar(onde))
    c = a.get_editor_property("point_light_component")
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity_units(unreal.LightUnits.CANDELAS)
    c.set_intensity(candelas)
    c.set_light_color(unreal.LinearColor(*cor, 1))
    c.set_attenuation_radius(alcance * 100)
    c.set_volumetric_scattering_intensity(volume)


def ceu_e_luz():
    sol = por(unreal.DirectionalLight, "Sol", unreal.Vector(0, 0, 3000), unreal.Rotator(roll=0, pitch=SOL_ALTURA, yaw=SOL_LADO))
    c = sol.get_component_by_class(unreal.DirectionalLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_atmosphere_sun_light(True)
    c.set_intensity(SOL_FORCA)
    c.set_light_color(unreal.LinearColor(1, .84, .62, 1))
    c.set_volumetric_scattering_intensity(1.6)
    c.set_enable_light_shaft_bloom(True)
    por(unreal.SkyAtmosphere, "Atmosfera")
    ceu = por(unreal.SkyLight, "Luz do ceu").get_component_by_class(unreal.SkyLightComponent)
    ceu.set_mobility(unreal.ComponentMobility.MOVABLE)
    ceu.set_real_time_capture(True)
    tentar("nuvens", por, unreal.VolumetricCloud, "Nuvens")


def nevoa():
    c = por(unreal.ExponentialHeightFog, "Nevoa").get_component_by_class(unreal.ExponentialHeightFogComponent)
    c.set_fog_density(NEVOA)
    c.set_fog_height_falloff(.12)
    c.set_volumetric_fog(True)
    c.set_volumetric_fog_distance(9000)
    c.set_volumetric_fog_scattering_distribution(.55)


def acabamento():
    v = por(unreal.PostProcessVolume, "Acabamento")
    v.set_editor_property("unbound", True)
    s = v.get_editor_property("settings")
    for k, valor in dict(auto_exposure_bias=EXPOSICAO, bloom_intensity=.8, vignette_intensity=.35, color_saturation=unreal.Vector4(.94, .94, .94, 1),
                         lumen_ray_lighting_mode=unreal.LumenRayLightingModeOverride.HIT_LIGHTING).items():
        s.set_editor_property("override_" + k, True)
        s.set_editor_property(k, valor)
    v.set_editor_property("settings", s)


def achar_fbx(*pedacos):
    if not ARTES.is_dir():
        return []
    return sorted((p for p in ARTES.rglob("*") if p.suffix.lower() == ".fbx" and any(x in p.stem.lower() for x in pedacos)), key=lambda p: len(p.name))


def boneco(nome, arquivo, onde, altura, giro, anims_fora=(), material=None):
    vindos = importar(arquivo, f"{PASTA}/Bonecos/{nome}", opcoes_boneco())
    malhas = do_tipo(vindos, unreal.SkeletalMesh)
    if not malhas:
        raise RuntimeError(f"{arquivo.name} não trouxe um boneco com esqueleto")
    malha = malhas[0]
    for f in anims_fora:
        importar(f, f"{PASTA}/Bonecos/{nome}/Anims", opcoes_boneco(malha.get_editor_property("skeleton")))
    anims = da_pasta(f"{PASTA}/Bonecos/{nome}", unreal.AnimSequence)
    b = malha.get_bounds()
    centro, meio = b.get_editor_property("origin"), b.get_editor_property("box_extent")
    e = altura * 100 / max(meio.z * 2, 1e-3)
    p = lugar(onde)
    p.z -= (centro.z - meio.z) * e
    a = por(unreal.SkeletalMeshActor, nome, p, unreal.Rotator(roll=0, pitch=0, yaw=giro))
    a.set_actor_scale3d(unreal.Vector(e, e, e))
    c = a.get_editor_property("skeletal_mesh_component")
    c.set_skinned_asset_and_update(malha)
    if material:
        for i in range(c.get_num_materials()):
            c.set_material(i, material)
    parado = sorted((x for x in anims if "idle" in x.get_name().lower()), key=lambda x: (len(x.get_name()), x.get_name()))
    if parado:
        c.override_animation_data(parado[0], True, True, 0.0, 1.0)
        c.set_update_animation_in_editor(True)
    else:
        avisos.append(f"{nome}: entrou sem animação de parado (pose de braços abertos)")
    return c


def na_mao(c, material):
    arq = achar_fbx("sword_1handed")
    if not arq:
        return
    espada = do_tipo(importar(arq[0], f"{PASTA}/Bonecos/Espada", opcoes_malha()), unreal.StaticMesh)[0]
    mao = next((n for n in ("handslot.r", "handslot_r") if c.does_socket_exist(n)), None)
    if not mao:
        raise RuntimeError("não achei o osso da mão direita")
    a = por(unreal.StaticMeshActor, "Espada")
    m = a.get_editor_property("static_mesh_component")
    m.set_mobility(unreal.ComponentMobility.MOVABLE)
    m.set_static_mesh(espada)
    m.set_material(0, material)
    regra = unreal.AttachmentRule
    m.attach_to_component(c, mao, regra.SNAP_TO_TARGET, regra.SNAP_TO_TARGET, regra.SNAP_TO_TARGET, False)
    # cada FBX chega na sua unidade: vale a proporção entre os modelos (espada 1,775; cavaleiro 2,543 de altura, aqui com 1,9 m)
    m.set_absolute(False, False, True)
    e = 190 * 1.775 / 2.543 / max(espada.get_bounds().get_editor_property("box_extent").z * 2, 1e-3)
    m.set_world_scale3d(unreal.Vector(e, e, e))
    r, p, y = GIRO_DA_ESPADA
    m.set_relative_rotation(unreal.Rotator(roll=r, pitch=p, yaw=y), False, False)


def pele_do_cavaleiro():
    """O FBX do KayKit não leva a textura junto: ela é o knight_texture.png da mesma pasta."""
    arq = next(iter(sorted(ARTES.rglob("knight_texture.png"))), None)
    if not arq:
        raise RuntimeError(f"não achei knight_texture.png em {ARTES}")
    return material_textura("cavaleiro", do_tipo(importar(arq, f"{PASTA}/Texturas"), unreal.Texture2D)[0])


def bonecos(cena):
    lobo = achar_fbx("wolf", "lobo")
    if lobo:
        tentar("lobo", boneco, "Lobo", lobo[0], cena["lobo"], cena["lobo_altura"], GIRO_DO_LOBO, (), material_liso("pelo_cinza", .2, .24, .31))
    else:
        avisos.append(f"lobo: não achei um arquivo Wolf.fbx em {ARTES}")
    cav = achar_fbx("knight", "cavaleiro")
    if cav:
        pele = tentar("textura do cavaleiro", pele_do_cavaleiro)
        c = tentar("cavaleiro", boneco, "Cavaleiro", cav[0], cena["cavaleiro"], cena["cavaleiro_altura"], GIRO_DO_CAVALEIRO,
                   achar_fbx("rig_medium_general")[:1], pele)
        if c:
            tentar("espada", na_mao, c, pele)
    else:
        avisos.append(f"cavaleiro: não achei um arquivo Knight.fbx em {ARTES}")


def fase_limpa():
    fases = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not biblio.does_asset_exist(FASE):
        if not fases.new_level(FASE):
            raise RuntimeError("não consegui criar a fase")
        return fases
    fases.load_level(FASE)
    atores = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in atores.get_all_level_actors():
        if not isinstance(a, unreal.WorldSettings) and type(a) is not unreal.Brush:   # o volume de acabamento também é um Brush
            atores.destroy_actor(a)
    return fases


def montar():
    avisos.clear()
    try:
        _montar()
        texto = "Cena montada. Aperte Play (Alt+P) para voar por ela: WASD e mouse.\n\nFoto: menu Cardinal > Tirar foto, quando o aviso de shaders no canto sumir."
        if avisos:
            texto += "\n\nFicou faltando:\n- " + "\n- ".join(avisos)
    except Exception as e:
        texto = f"A cena não terminou de montar: {e}\n\nMe mande o arquivo Saved/cardinal.txt."
        avisos.append(traceback.format_exc())
        unreal.log_error(traceback.format_exc())
    (PROJETO / "Saved").mkdir(exist_ok=True)
    (PROJETO / "Saved" / "cardinal.txt").write_text(unreal.SystemLibrary.get_engine_version() + "\n" + texto + "\n\n" + "\n".join(avisos), encoding="utf-8")
    unreal.EditorDialog.show_message("Cardinal", texto, unreal.AppMsgType.OK)


def _montar():
    cena = json.loads((ORIGEM / "cena.json").read_text(encoding="utf-8"))
    # o importador clássico de FBX respeita as opções acima à risca
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    fases = fase_limpa()
    with unreal.ScopedSlowTask(len(cena["pecas"]) + 4, "Montando Veldrava...") as barra:
        barra.make_dialog(False)
        barra.enter_progress_frame(1, "Texturas e materiais")
        mats = {"janela": material_luz("janela", 1, .5, .15, 14), "brasa": material_luz("brasa", 1, .22, .03, 45)}
        grao = do_tipo(importar(ORIGEM / "Texturas" / "detalhe.png", f"{PASTA}/Texturas"), unreal.Texture2D)[0]
        for arq in sorted((ORIGEM / "Texturas").iterdir()):
            if arq.stem != "detalhe" and arq.suffix in (".png", ".jpg"):
                tex = do_tipo(importar(arq, f"{PASTA}/Texturas"), unreal.Texture2D)
                if not tex:
                    raise RuntimeError(f"a textura {arq.name} não entrou")
                mats[arq.stem] = material_textura(arq.stem, tex[0], grao if arq.stem == "terreno" else None)
        malhas = {}
        for nome in cena["pecas"]:
            barra.enter_progress_frame(1, f"Modelo: {nome}")
            m = do_tipo(importar(ORIGEM / "Modelos" / f"{nome}.fbx", f"{PASTA}/Modelos", opcoes_malha()), unreal.StaticMesh)
            if not m:
                raise RuntimeError(f"o modelo {nome}.fbx não entrou")
            malhas[nome] = m[0]
        barra.enter_progress_frame(1, "Luz, névoa e céu")
        giro, escala = ajuste_de_eixos(malhas["marcador"], cena["marcador"])
        for nome, malha in malhas.items():
            if nome == "marcador":
                continue
            slots = [str(s.get_editor_property("material_slot_name")) for s in malha.get_editor_property("static_materials")]
            for i, slot in enumerate(slots):
                if slot in mats:
                    malha.set_material(i, mats[slot])
                elif len(slots) == len(cena["pecas"][nome]["materiais"]):
                    malha.set_material(i, mats[cena["pecas"][nome]["materiais"][i]])
                else:
                    avisos.append(f"{nome}: não reconheci o material '{slot}'")
            a = por(unreal.StaticMeshActor, nome, None, giro)
            a.set_actor_scale3d(unreal.Vector(escala, escala, escala))
            c = a.get_editor_property("static_mesh_component")
            c.set_static_mesh(malha)
            if nome in ("capim", "flores", "brasas"):
                c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            if nome == "brasas":
                c.set_cast_shadow(False)
        ceu_e_luz()
        tentar("névoa", nevoa)
        tentar("acabamento", acabamento)
        tentar("luz da porta", luz_ponto, "Brasa da Porta", cena["fresta"], (1, .28, .06), 260, 26, 4.0)
        tentar("luz do lampião", luz_ponto, "Lampiao", cena["lampiao"], (1, .55, .2), 30, 9)
        tentar("luz da janela", luz_ponto, "Janela", cena["janela"], (1, .55, .2), 6, 9)     # fica colada na parede: pouco já ilumina
        barra.enter_progress_frame(1, "Lobo e cavaleiro")
        bonecos(cena)
        barra.enter_progress_frame(1, "Câmera")
        onde, olhar = lugar(cena["camera"]), lugar(cena["olhar"])
        vista = unreal.MathLibrary.find_look_at_rotation(onde, olhar)
        cam = por(unreal.CameraActor, "Camera da foto", onde, vista)
        cam.get_editor_property("camera_component").set_field_of_view(62)
        por(unreal.PlayerStart, "Inicio", onde, unreal.Rotator(roll=0, pitch=0, yaw=vista.yaw))
        unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(onde, vista)
    biblio.save_directory(PASTA, only_if_is_dirty=True, recursive=True)
    fases.save_current_level()


def foto():
    cams = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, unreal.CameraActor)]
    if not cams:
        unreal.EditorDialog.show_message("Cardinal", "Monte a cena primeiro.", unreal.AppMsgType.OK)
        return
    unreal.AutomationLibrary.take_high_res_screenshot(2560, 1440, "veldrava.png", cams[0])
    unreal.log("Cardinal: foto em Saved/Screenshots/WindowsEditor/veldrava.png")


if __name__ == "__main__":
    montar()
