// Peças de interface montadas por código (painéis, textos, botões), no mesmo visual do HUD.
using System;
using UnityEngine;
using UnityEngine.UI;

namespace Cardinal
{
    public static class Ui
    {
        public static readonly Color Moldura = new Color32(0x1d, 0x16, 0x11, 245);
        public static readonly Color Ouro = new Color32(0xf2, 0xc3, 0x5a, 255);
        public static readonly Color Texto = new Color32(0xf3, 0xea, 0xd8, 255);
        public static readonly Color Suave = new Color32(0xc9, 0xb8, 0x9c, 255);
        public static readonly Color CorDoBotao = new Color32(0x3a, 0x2a, 0x1e, 255);
        public static readonly Color BotaoBom = new Color32(0x2f, 0x6a, 0x3c, 255);

        static Font fonte;
        public static Font Fonte { get { if (fonte == null) fonte = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf"); return fonte; } }

        public static RectTransform Tela(string nome, int ordem)
        {
            var go = new GameObject(nome, typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            var c = go.GetComponent<Canvas>();
            c.renderMode = RenderMode.ScreenSpaceOverlay;
            c.sortingOrder = ordem;
            var e = go.GetComponent<CanvasScaler>();
            e.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            e.referenceResolution = new Vector2(1600, 900);
            e.matchWidthOrHeight = 0.5f;
            return (RectTransform)go.transform;
        }

        public static RectTransform Caixa(Transform pai, string nome, Vector2 ancora, Vector2 pivo, Vector2 pos, Vector2 tam, Color cor)
        {
            var go = new GameObject(nome, typeof(RectTransform), typeof(Image));
            var rt = (RectTransform)go.transform;
            rt.SetParent(pai, false);
            rt.anchorMin = rt.anchorMax = ancora;
            rt.pivot = pivo;
            rt.anchoredPosition = pos;
            rt.sizeDelta = tam;
            go.GetComponent<Image>().color = cor;
            return rt;
        }

        public static Text Rotulo(Transform pai, string txt, int tam, Color cor, TextAnchor al, Vector2 ancora, Vector2 pivo, Vector2 pos, Vector2 size)
        {
            var go = new GameObject("Texto", typeof(RectTransform), typeof(Text));
            var rt = (RectTransform)go.transform;
            rt.SetParent(pai, false);
            rt.anchorMin = rt.anchorMax = ancora;
            rt.pivot = pivo;
            rt.anchoredPosition = pos;
            rt.sizeDelta = size;
            var t = go.GetComponent<Text>();
            t.font = Fonte;
            t.fontSize = tam;
            t.color = cor;
            t.alignment = al;
            t.text = txt;
            t.raycastTarget = false;
            return t;
        }

        public static Button Botao(Transform pai, string txt, Vector2 ancora, Vector2 pivo, Vector2 pos, Vector2 tam, Action aoClicar, Color? cor = null)
        {
            var rt = Caixa(pai, "Botao " + txt, ancora, pivo, pos, tam, cor ?? CorDoBotao);
            var img = rt.GetComponent<Image>();
            img.sprite = Visual.Painel;
            img.type = Image.Type.Sliced;
            img.pixelsPerUnitMultiplier = 2.5f;
            var o = rt.gameObject.AddComponent<Outline>();
            o.effectColor = new Color32(0x8a, 0x6a, 0x3a, 180);
            var b = rt.gameObject.AddComponent<Button>();
            var cores = b.colors;
            cores.highlightedColor = new Color(1.25f, 1.25f, 1.25f, 1f);
            cores.pressedColor = new Color(0.8f, 0.8f, 0.8f, 1f);
            b.colors = cores;
            b.onClick.AddListener(Sons.Click);
            if (aoClicar != null) b.onClick.AddListener(() => aoClicar());
            Rotulo(rt, txt, 14, Texto, TextAnchor.MiddleCenter, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, tam);
            return b;
        }

        public static void Limpar(Transform t)
        {
            for (int i = t.childCount - 1; i >= 0; i--) UnityEngine.Object.Destroy(t.GetChild(i).gameObject);
        }
    }
}
