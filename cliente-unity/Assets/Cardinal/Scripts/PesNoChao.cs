// Impede que um personagem Humanoid afunde no chão: se a animação leva os pés abaixo da altura que eles têm
// com o modelo em repouso, levanta o modelo o que faltar. Só o desenho: a posição do jogo não muda.
using UnityEngine;

namespace Cardinal
{
    public class PesNoChao : MonoBehaviour
    {
        Animator animador;
        Transform peE, peD;
        [Tooltip("Altura do tornozelo com o modelo em repouso, em metros (medida ao montar a cena)")]
        public float tornozelo = 0.1f;
        float baseY, ajuste;

        void Start()
        {
            baseY = transform.localPosition.y;
            animador = GetComponentInChildren<Animator>();
            if (animador == null || !animador.isHuman) { enabled = false; return; }
            peE = animador.GetBoneTransform(HumanBodyBones.LeftFoot);
            peD = animador.GetBoneTransform(HumanBodyBones.RightFoot);
            if (peE == null || peD == null || transform.parent == null) enabled = false;
        }

        void LateUpdate()
        {
            // altura do pé mais baixo em relação ao chão do personagem, descontado o ajuste já aplicado
            float pe = Mathf.Min(peE.position.y, peD.position.y) - transform.parent.position.y - ajuste;
            float falta = Mathf.Clamp(tornozelo - pe, 0f, 1.5f);
            // sobe na hora (nunca enterra) e desce suave
            ajuste = falta > ajuste ? falta : Mathf.Lerp(ajuste, falta, 10f * Time.deltaTime);
            var p = transform.localPosition;
            transform.localPosition = new Vector3(p.x, baseY + ajuste, p.z);
        }
    }
}
