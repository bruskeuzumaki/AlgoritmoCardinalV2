// Quando um painel (Guilda, forja) está aberto, o mundo não recebe teclas: nada de andar ou usar habilidades.
namespace Cardinal
{
    public static class Interface
    {
        public static bool Ocupada;

        // sair do Play com um painel aberto não pode deixar o próximo Play com as teclas travadas
        [UnityEngine.RuntimeInitializeOnLoadMethod(UnityEngine.RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Reiniciar() { Ocupada = false; }
    }
}
