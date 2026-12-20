#include "BonecoAnim.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BoneContainer.h"

namespace
{
	FPasso Passo_(float Giro, float Inclina, const FVector& Quadril, const FVector& Mao, const FVector& Lamina, const FVector& Outra)
	{
		FPasso P;
		P.Giro = Giro;
		P.Inclina = Inclina;
		P.Peso = 1.f;
		P.Quadril = Quadril;
		P.Mao = Mao;
		P.Lamina = Lamina.GetSafeNormal();
		P.Outra = Outra;
		return P;
	}

	struct FGuarda { FPasso Passo; FVector PeEsquerdo, PeDireito; EGolpe Um, Outro; };
	// Fio: só lâmina procura o lado do corte. Manda: até quando o golpe comum não o interrompe (0: até seguir o movimento). Depois: o que vem emendado
	struct FGolpe { float T[3]; FPasso Chaves[3]; float Fim; FVector Plano; float Fio = 1.f; float Manda = 0.f; EGolpe Depois = EGolpe::Nenhum; };

	// A mão livre nunca passa de y 4 nos golpes comuns (os do ataque automático): antes ia 14 a 26 cm atrás do corpo ao fim do golpe, e quem jogava via "a mão indo para trás" (relato do autor, 20/12/2026).
	// aprendiz: a ponta baixa e as duas mãos perto do cabo; guerreiro: guarda média, ponta nos olhos do outro;
	// ferreiro: a espada no ombro, como um martelo; guardião: a lâmina em pé diante do corpo.
	const FGuarda Guardas[] = {
		{Passo_(8.0f, 12.0f, FVector(0.0, 2.0, -6.0), FVector(-13.0, 40.0, 102.0), FVector(0.28, 0.9, 0.34), FVector(0.0, 40.0, 97.0)), FVector(2.0, 10.0, 0.0), FVector(-2.0, -6.0, 0.0), EGolpe::Descendente, EGolpe::Reves},
		{Passo_(24.0f, 7.0f, FVector(0.0, -2.0, -9.0), FVector(-21.0, 34.0, 110.0), FVector(0.22, 0.8, 0.56), FVector(27.0, 24.0, 114.0)), FVector(2.0, 22.0, 0.0), FVector(-7.0, -17.0, 0.0), EGolpe::Descendente, EGolpe::Reves},
		{Passo_(20.0f, 9.0f, FVector(0.0, 0.0, -8.0), FVector(-27.0, 15.0, 138.0), FVector(-0.1, -0.8, 0.59), FVector(25.0, 17.0, 102.0)), FVector(9.0, 10.0, 0.0), FVector(-9.0, -8.0, 0.0), EGolpe::Descendente, EGolpe::Arco},
		{Passo_(14.0f, -1.0f, FVector(0.0, -2.0, -5.0), FVector(-17.0, 33.0, 118.0), FVector(0.16, 0.12, 0.98), FVector(9.0, 29.0, 126.0)), FVector(5.0, 12.0, 0.0), FVector(-8.0, -10.0, 0.0), EGolpe::Reves, EGolpe::Estocada},
		// mago: o cajado em pé ao lado e a outra mão aberta, sentindo o ar; caçador: o arco baixo, de lado; sacerdotisa: ereta, o báculo à frente
		{Passo_(20.0f, 3.0f, FVector(0.0, -1.0, -5.0), FVector(-31.0, 25.0, 108.0), FVector(0.06, 0.14, 0.99), FVector(27.0, 36.0, 108.0)), FVector(3.0, 14.0, 0.0), FVector(-7.0, -9.0, 0.0), EGolpe::Lancar, EGolpe::Lancar},
		{Passo_(-30.0f, 5.0f, FVector(0.0, 0.0, -7.0), FVector(-22.0, 36.0, 100.0), FVector(0.36, 0.22, 0.9), FVector(8.0, 26.0, 104.0)), FVector(4.0, -10.0, 0.0), FVector(-4.0, 15.0, 0.0), EGolpe::Atirar, EGolpe::Atirar},
		{Passo_(6.0f, -2.0f, FVector(0.0, 0.0, -2.0), FVector(-24.0, 27.0, 106.0), FVector(0.0, 0.08, 1.0), FVector(13.0, 29.0, 120.0)), FVector(1.0, 5.0, 0.0), FVector(-2.0, -3.0, 0.0), EGolpe::Cantar, EGolpe::Cantar}};

	// o que o corpo segura enquanto conjura, na ordem de Mago, Cacador e Sacerdotisa
	const FPasso Conjuras[] = {
		Passo_(26.0f, -7.0f, FVector(0.0, -4.0, -4.0), FVector(-34.0, 16.0, 142.0), FVector(-0.05, 0.28, 0.96), FVector(22.0, 48.0, 140.0)),
		Passo_(-58.0f, 0.0f, FVector(0.0, 0.0, -7.0), FVector(-10.0, 61.0, 142.0), FVector(0.0, 0.05, 1.0), FVector(5.0, 2.0, 150.0)),
		Passo_(0.0f, -9.0f, FVector(0.0, -1.0, 0.0), FVector(-32.0, 22.0, 150.0), FVector(-0.08, 0.05, 1.0), FVector(32.0, 24.0, 144.0))};

	// o mesmo para quem leva espada, na ordem de EPreparo
	const FPasso Preparos[] = {
		// ressoar: a lâmina em pé diante do rosto, e a palma nela, ouvindo
		Passo_(4.0f, 2.0f, FVector(0.0, -3.0, -7.0), FVector(-12.0, 33.0, 122.0), FVector(0.0, 0.06, 1.0), FVector(5.0, 37.0, 146.0)),
		// martelar: o peso todo atrás do ombro
		Passo_(42.0f, -10.0f, FVector(-5.0, -10.0, -10.0), FVector(-36.0, -8.0, 172.0), FVector(-0.30, -0.84, 0.45), FVector(-18.0, 2.0, 166.0)),
		// consertar: um joelho quase no chão, a lâmina deitada na frente e a outra mão batendo
		Passo_(10.0f, 24.0f, FVector(0.0, -4.0, -36.0), FVector(-22.0, 36.0, 78.0), FVector(0.95, 0.28, 0.05), FVector(14.0, 46.0, 96.0)),
		// socorrer: abaixado, a espada longe do caminho e a mão estendida para quem caiu
		Passo_(22.0f, 30.0f, FVector(0.0, 2.0, -38.0), FVector(-38.0, -4.0, 84.0), FVector(-0.35, -0.75, -0.35), FVector(10.0, 58.0, 62.0))};

	// armar, acertar, seguir o movimento; depois o corpo volta à guarda. Plano nulo: o que contém armar e acertar.
	const FGolpe Golpes[] = {
		{{0.17f, 0.27f, 0.44f},
		 {Passo_(44.0f, -5.0f, FVector(-3.0, -9.0, -3.0), FVector(-40.0, -12.0, 170.0), FVector(0.1, -0.62, 0.78), FVector(20.0, 38.0, 128.0)),
		  Passo_(-12.0f, 13.0f, FVector(2.0, 11.0, -12.0), FVector(-8.0, 52.0, 126.0), FVector(0.3, 0.94, 0.1), FVector(30.0, 10.0, 108.0)),
		  Passo_(-44.0f, 20.0f, FVector(5.0, 13.0, -15.0), FVector(26.0, 24.0, 88.0), FVector(0.72, 0.1, -0.68), FVector(34.0, 4.0, 104.0))}, 0.86f, FVector(0.0, 0.0, 0.0)},
		{{0.17f, 0.27f, 0.44f},
		 {Passo_(-46.0f, 3.0f, FVector(4.0, -7.0, -5.0), FVector(27.0, 24.0, 134.0), FVector(0.7, -0.55, 0.45), FVector(30.0, 18.0, 108.0)),
		  Passo_(4.0f, 10.0f, FVector(-1.0, 10.0, -11.0), FVector(-16.0, 52.0, 126.0), FVector(-0.06, 0.99, 0.06), FVector(32.0, 8.0, 112.0)),
		  Passo_(46.0f, 8.0f, FVector(-5.0, 9.0, -10.0), FVector(-58.0, 10.0, 128.0), FVector(-0.9, -0.3, 0.3), FVector(34.0, 26.0, 118.0))}, 0.86f, FVector(0.0, 0.0, 0.0)},
		{{0.14f, 0.24f, 0.4f},
		 {Passo_(46.0f, 6.0f, FVector(-2.0, -11.0, -9.0), FVector(-35.0, -18.0, 124.0), FVector(0.16, 0.98, 0.06), FVector(18.0, 42.0, 128.0)),
		  Passo_(-36.0f, 20.0f, FVector(0.0, 22.0, -15.0), FVector(-9.0, 74.0, 134.0), FVector(0.03, 1.0, 0.03), FVector(36.0, 4.0, 116.0)),
		  Passo_(-32.0f, 18.0f, FVector(0.0, 19.0, -14.0), FVector(-10.0, 66.0, 132.0), FVector(0.03, 1.0, 0.0), FVector(35.0, 4.0, 114.0))}, 0.82f, FVector(-1.0, 0.0, 0.0)},
		{{0.24f, 0.36f, 0.58f},
		 {Passo_(58.0f, -6.0f, FVector(-5.0, -8.0, -8.0), FVector(-54.0, -26.0, 138.0), FVector(-0.45, -0.85, 0.28), FVector(16.0, 36.0, 124.0)),
		  Passo_(2.0f, 10.0f, FVector(0.0, 12.0, -15.0), FVector(-22.0, 52.0, 122.0), FVector(-0.2, 0.98, 0.02), FVector(34.0, 10.0, 114.0)),
		  Passo_(-62.0f, 12.0f, FVector(6.0, 9.0, -13.0), FVector(30.0, 28.0, 112.0), FVector(0.97, 0.15, -0.18), FVector(32.0, 4.0, 116.0))}, 1.12f, FVector(0.0, 0.0, 0.0)},
		// lançar (ataque comum do mago): o cajado se ergue junto ao corpo e aponta. A mão do cajado não vai atrás do ombro: antes ia a 42 cm para o lado e 2 cm para trás, e parecia arremesso de bola
		{{0.12f, 0.21f, 0.40f},
		 {Passo_(26.0f, -3.0f, FVector(-1.0, -4.0, -3.0), FVector(-33.0, 14.0, 128.0), FVector(-0.05, 0.16, 0.98), FVector(16.0, 44.0, 130.0)),
		  Passo_(-28.0f, 14.0f, FVector(1.0, 12.0, -10.0), FVector(-12.0, 60.0, 130.0), FVector(0.02, 0.74, 0.67), FVector(30.0, 10.0, 112.0)),
		  Passo_(-24.0f, 12.0f, FVector(1.0, 11.0, -10.0), FVector(-13.0, 56.0, 128.0), FVector(0.02, 0.7, 0.71), FVector(29.0, 10.0, 112.0))}, 0.80f, FVector(-1.0, 0.0, 0.0), 0.f},
		// erguer: para o alto com as duas mãos, e bate no chão
		{{0.20f, 0.34f, 0.62f},
		 {Passo_(6.0f, -15.0f, FVector(0.0, -6.0, 0.0), FVector(-15.0, 20.0, 182.0), FVector(0.0, 0.1, 1.0), FVector(12.0, 22.0, 174.0)),
		  Passo_(-6.0f, 17.0f, FVector(0.0, 10.0, -14.0), FVector(-14.0, 44.0, 104.0), FVector(0.0, 0.2, 0.98), FVector(24.0, 34.0, 106.0)),
		  Passo_(-6.0f, 14.0f, FVector(0.0, 9.0, -13.0), FVector(-14.0, 42.0, 104.0), FVector(0.0, 0.18, 0.98), FVector(26.0, 32.0, 106.0))}, 1.05f, FVector(-1.0, 0.0, 0.0), 0.f},
		// colher: a mão livre vai até o calor e o traz ao peito
		{{0.15f, 0.28f, 0.50f},
		 {Passo_(34.0f, 9.0f, FVector(0.0, 8.0, -8.0), FVector(-34.0, 4.0, 112.0), FVector(0.0, 0.05, 1.0), FVector(8.0, 64.0, 136.0)),
		  Passo_(-8.0f, -4.0f, FVector(0.0, -4.0, -5.0), FVector(-32.0, 24.0, 112.0), FVector(0.0, 0.1, 1.0), FVector(14.0, 24.0, 124.0)),
		  Passo_(-6.0f, -5.0f, FVector(0.0, -4.0, -5.0), FVector(-32.0, 24.0, 112.0), FVector(0.0, 0.1, 1.0), FVector(10.0, 22.0, 126.0))}, 0.86f, FVector(-1.0, 0.0, 0.0), 0.f},
		// atirar: a mão direita firma o arco, a esquerda traz a corda ao rosto e solta. Soltar é um recuo curto junto ao rosto: a mão fica junto ao rosto, no canto da boca (y de +8), e o recuo do tiro leva só 1 cm para trás da orelha: antes ela ia a 8 cm atrás da cabeça
		{{0.18f, 0.25f, 0.42f},
		 {Passo_(-58.0f, 0.0f, FVector(0.0, 0.0, -7.0), FVector(-10.0, 61.0, 142.0), FVector(0.0, 0.05, 1.0), FVector(5.0, 8.0, 149.0)),
		  Passo_(-58.0f, -2.0f, FVector(0.0, -1.0, -7.0), FVector(-10.0, 62.0, 142.0), FVector(0.0, 0.08, 1.0), FVector(7.0, 5.0, 150.0)),
		  Passo_(-54.0f, 0.0f, FVector(0.0, 0.0, -7.0), FVector(-11.0, 60.0, 138.0), FVector(0.05, 0.15, 0.98), FVector(9.0, -1.0, 149.0))}, 0.80f, FVector(-1.0, 0.0, 0.0), 0.f},
		// cantar: os braços se abrem e os sinos balançam uma vez
		{{0.18f, 0.30f, 0.60f},
		 {Passo_(4.0f, -9.0f, FVector(0.0, -2.0, 0.0), FVector(-29.0, 23.0, 152.0), FVector(0.06, 0.05, 1.0), FVector(29.0, 25.0, 143.0)),
		  Passo_(4.0f, -5.0f, FVector(0.0, 2.0, -2.0), FVector(-26.0, 32.0, 138.0), FVector(-0.14, 0.16, 0.98), FVector(31.0, 34.0, 130.0)),
		  Passo_(3.0f, -5.0f, FVector(0.0, 1.0, -1.0), FVector(-27.0, 29.0, 143.0), FVector(0.07, 0.08, 1.0), FVector(31.0, 31.0, 134.0))}, 0.98f, FVector(-1.0, 0.0, 0.0), 0.f},
		// firme: as duas mãos no cabo, do alto da cabeça até quase o chão, e o corpo desce junto
		{{0.26f, 0.38f, 0.62f},
		 {Passo_(8.0f, -18.0f, FVector(-2.0, -10.0, -3.0), FVector(-12.0, -2.0, 190.0), FVector(0.05, -0.93, 0.36), FVector(3.0, 2.0, 184.0)),
		  Passo_(-4.0f, 24.0f, FVector(0.0, 18.0, -20.0), FVector(-8.0, 54.0, 106.0), FVector(0.03, 0.98, 0.16), FVector(4.0, 46.0, 100.0)),
		  Passo_(-6.0f, 36.0f, FVector(0.0, 18.0, -27.0), FVector(-5.0, 42.0, 64.0), FVector(0.04, 0.88, -0.46), FVector(6.0, 35.0, 62.0))}, 1.15f, FVector(0.0, 0.0, 0.0)},
		// arremeter: o corpo inteiro atrás da ponta, e fica lá um instante
		{{0.09f, 0.19f, 0.54f},
		 {Passo_(48.0f, 10.0f, FVector(-2.0, -8.0, -12.0), FVector(-34.0, -14.0, 118.0), FVector(0.12, 0.99, 0.08), FVector(16.0, 44.0, 124.0)),
		  Passo_(-46.0f, 38.0f, FVector(0.0, 32.0, -32.0), FVector(-5.0, 88.0, 102.0), FVector(0.0, 1.0, 0.04), FVector(40.0, -20.0, 112.0)),
		  Passo_(-42.0f, 35.0f, FVector(0.0, 29.0, -30.0), FVector(-6.0, 82.0, 102.0), FVector(0.0, 1.0, 0.10), FVector(40.0, -18.0, 110.0))}, 0.98f, FVector(-1.0, 0.0, 0.0)},
		// ressoar: um corte largo da direita, e a volta, subindo: dois arcos que se respondem
		{{0.15f, 0.26f, 0.42f},
		 {Passo_(58.0f, -6.0f, FVector(-5.0, -8.0, -8.0), FVector(-52.0, -18.0, 138.0), FVector(-0.45, -0.85, 0.28), FVector(16.0, 36.0, 124.0)),
		  Passo_(2.0f, 10.0f, FVector(0.0, 12.0, -15.0), FVector(-22.0, 52.0, 118.0), FVector(-0.2, 0.98, 0.02), FVector(34.0, 10.0, 114.0)),
		  Passo_(-62.0f, 14.0f, FVector(6.0, 9.0, -14.0), FVector(30.0, 20.0, 100.0), FVector(0.85, -0.35, -0.38), FVector(32.0, -26.0, 112.0))}, 0.60f, FVector(0.0, 0.0, 0.0), 1.f, 0.f, EGolpe::Volta},
		{{0.10f, 0.22f, 0.46f},
		 {Passo_(-64.0f, 12.0f, FVector(6.0, 7.0, -15.0), FVector(30.0, 16.0, 98.0), FVector(0.80, -0.45, -0.40), FVector(32.0, -26.0, 112.0)),
		  Passo_(0.0f, 4.0f, FVector(0.0, 11.0, -12.0), FVector(-14.0, 54.0, 130.0), FVector(0.05, 0.96, 0.28), FVector(34.0, 6.0, 110.0)),
		  Passo_(56.0f, -8.0f, FVector(-5.0, 6.0, -7.0), FVector(-50.0, 14.0, 172.0), FVector(-0.60, -0.10, 0.79), FVector(26.0, 34.0, 114.0))}, 1.02f, FVector(0.0, 0.0, 0.0)},
		// acender: a palma corre a lâmina deitada, que pega fogo, e o corte sai de baixo para cima
		{{0.30f, 0.42f, 0.64f},
		 {Passo_(-22.0f, 8.0f, FVector(2.0, -4.0, -12.0), FVector(-18.0, 38.0, 112.0), FVector(0.95, 0.22, -0.20), FVector(26.0, 46.0, 112.0)),
		  Passo_(6.0f, 8.0f, FVector(0.0, 13.0, -14.0), FVector(-12.0, 56.0, 112.0), FVector(0.04, 0.97, 0.22), FVector(34.0, 18.0, 108.0)),
		  Passo_(42.0f, -10.0f, FVector(-4.0, 9.0, -4.0), FVector(-42.0, 24.0, 176.0), FVector(-0.35, -0.10, 0.93), FVector(28.0, 30.0, 110.0))}, 1.05f, FVector(0.0, 0.0, 0.0)},
		// martelar: bate no chão como em bigorna, e a lâmina volta um palmo
		{{0.14f, 0.27f, 0.50f},
		 {Passo_(40.0f, -14.0f, FVector(-5.0, -9.0, -5.0), FVector(-34.0, -6.0, 182.0), FVector(-0.30, -0.80, 0.52), FVector(-17.0, 4.0, 176.0)),
		  Passo_(-14.0f, 34.0f, FVector(2.0, 18.0, -27.0), FVector(-4.0, 48.0, 70.0), FVector(0.08, 0.95, -0.30), FVector(8.0, 41.0, 68.0)),
		  Passo_(-12.0f, 28.0f, FVector(2.0, 16.0, -24.0), FVector(-5.0, 48.0, 84.0), FVector(0.08, 0.98, 0.10), FVector(7.0, 41.0, 80.0))}, 1.15f, FVector(0.0, 0.0, 0.0)},
		// brasa (dardo do mago): o cajado fica em pé e a mão livre empurra o calor para a frente, de palma aberta
		{{0.16f, 0.28f, 0.46f},
		 {Passo_(26.0f, -6.0f, FVector(0.0, -5.0, -4.0), FVector(-32.0, 22.0, 114.0), FVector(0.06, 0.12, 0.99), FVector(16.0, 22.0, 126.0)),
		  Passo_(4.0f, 10.0f, FVector(0.0, 10.0, -8.0), FVector(-30.0, 26.0, 112.0), FVector(0.06, 0.14, 0.99), FVector(6.0, 60.0, 136.0)),
		  Passo_(6.0f, 8.0f, FVector(0.0, 8.0, -7.0), FVector(-30.0, 26.0, 112.0), FVector(0.06, 0.14, 0.99), FVector(7.0, 56.0, 134.0))}, 0.85f, FVector(-1.0, 0.0, 0.0), 0.f},
		// mirar (flecha certeira do caçador): arco erguido, corda puxada até o rosto e segura um instante antes de soltar
		{{0.42f, 0.55f, 0.75f},
		 {Passo_(-58.0f, -4.0f, FVector(0.0, -1.0, -7.0), FVector(-10.0, 61.0, 150.0), FVector(0.0, 0.05, 1.0), FVector(5.0, 9.0, 151.0)),
		  Passo_(-58.0f, -6.0f, FVector(0.0, -2.0, -7.0), FVector(-10.0, 62.0, 150.0), FVector(0.0, 0.08, 1.0), FVector(7.0, 5.0, 151.0)),
		  Passo_(-54.0f, -3.0f, FVector(0.0, 0.0, -7.0), FVector(-11.0, 60.0, 146.0), FVector(0.05, 0.15, 0.98), FVector(9.0, -1.0, 149.0))}, 1.10f, FVector(-1.0, 0.0, 0.0), 0.f},
		// nota (nota aguda da sacerdotisa): o báculo aponta à frente e a outra mão sobe à boca, uma nota só, afiada
		{{0.12f, 0.20f, 0.50f},
		 {Passo_(6.0f, -4.0f, FVector(0.0, -2.0, -2.0), FVector(-26.0, 24.0, 110.0), FVector(0.0, 0.08, 1.0), FVector(14.0, 28.0, 126.0)),
		  Passo_(2.0f, 6.0f, FVector(0.0, 6.0, -4.0), FVector(-22.0, 58.0, 138.0), FVector(0.0, 0.55, 0.83), FVector(16.0, 34.0, 152.0)),
		  Passo_(3.0f, 4.0f, FVector(0.0, 4.0, -3.0), FVector(-24.0, 50.0, 132.0), FVector(0.0, 0.4, 0.92), FVector(16.0, 32.0, 150.0))}, 0.85f, FVector(-1.0, 0.0, 0.0), 0.f},
		// aparar: a lâmina atravessada diante do rosto, a outra mão firmando as costas dela, e os joelhos dobram
		{{0.09f, 0.16f, 1.25f},
		 {Passo_(-4.0f, 4.0f, FVector(0.0, -5.0, -12.0), FVector(-27.0, 38.0, 130.0), FVector(0.93, 0.10, 0.34), FVector(19.0, 41.0, 146.0)),
		  Passo_(-6.0f, 10.0f, FVector(0.0, 1.0, -16.0), FVector(-27.0, 45.0, 132.0), FVector(0.93, 0.10, 0.34), FVector(19.0, 48.0, 148.0)),
		  Passo_(-5.0f, 6.0f, FVector(0.0, -4.0, -14.0), FVector(-27.0, 40.0, 130.0), FVector(0.93, 0.10, 0.34), FVector(19.0, 43.0, 146.0))}, 1.70f, FVector(-1.0, 0.0, 0.0), 0.f, 0.55f},
		// respirar: o peito abre, os braços descem, e só depois a espada volta
		{{0.34f, 0.74f, 1.00f},
		 {Passo_(0.0f, -15.0f, FVector(0.0, -3.0, 2.0), FVector(-42.0, 8.0, 100.0), FVector(-0.20, 0.45, -0.87), FVector(42.0, 10.0, 100.0)),
		  Passo_(0.0f, 8.0f, FVector(0.0, 1.0, -5.0), FVector(-32.0, 22.0, 90.0), FVector(-0.10, 0.60, -0.79), FVector(32.0, 24.0, 90.0)),
		  Passo_(0.0f, 4.0f, FVector(0.0, 0.0, -5.0), FVector(-30.0, 24.0, 96.0), FVector(-0.05, 0.75, -0.66), FVector(30.0, 24.0, 96.0))}, 1.40f, FVector(-1.0, 0.0, 0.0), 0.f, 0.60f},
		// consertar: a última batida, e levanta
		{{0.10f, 0.18f, 0.34f},
		 {Passo_(8.0f, 20.0f, FVector(0.0, -4.0, -34.0), FVector(-22.0, 36.0, 80.0), FVector(0.95, 0.28, 0.05), FVector(14.0, 40.0, 120.0)),
		  Passo_(10.0f, 26.0f, FVector(0.0, -3.0, -36.0), FVector(-22.0, 36.0, 78.0), FVector(0.95, 0.28, 0.05), FVector(14.0, 46.0, 84.0)),
		  Passo_(8.0f, 18.0f, FVector(0.0, -3.0, -30.0), FVector(-24.0, 36.0, 88.0), FVector(0.80, 0.50, 0.30), FVector(18.0, 42.0, 96.0))}, 0.90f, FVector(-1.0, 0.0, 0.0), 0.f},
		// lacar (laço do caçador): o arco desce de lado e a mão livre recua baixa, e lança rente ao chão, um arremesso curto que solta o nó
		{{0.14f, 0.26f, 0.46f},
		 {Passo_(26.0f, 6.0f, FVector(0.0, -2.0, -10.0), FVector(-22.0, 30.0, 96.0), FVector(0.36, 0.22, 0.9), FVector(30.0, -8.0, 92.0)),
		  Passo_(-18.0f, 14.0f, FVector(0.0, 6.0, -14.0), FVector(-20.0, 34.0, 94.0), FVector(0.36, 0.22, 0.9), FVector(12.0, 48.0, 90.0)),
		  Passo_(-12.0f, 10.0f, FVector(0.0, 4.0, -12.0), FVector(-20.0, 34.0, 94.0), FVector(0.36, 0.22, 0.9), FVector(10.0, 42.0, 88.0))}, 0.95f, FVector(-1.0, 0.0, 0.0), 0.f},
		// acalmar (canto morno da sacerdotisa): o báculo em pé e a outra mão aberta desce devagar, como quem passa a palma numa ferida
		{{0.22f, 0.40f, 0.70f},
		 {Passo_(2.0f, -3.0f, FVector(0.0, -1.0, 0.0), FVector(-26.0, 24.0, 110.0), FVector(0.0, 0.05, 1.0), FVector(12.0, 30.0, 128.0)),
		  Passo_(3.0f, 5.0f, FVector(0.0, 3.0, -4.0), FVector(-26.0, 26.0, 108.0), FVector(0.0, 0.08, 1.0), FVector(10.0, 54.0, 112.0)),
		  Passo_(2.0f, 4.0f, FVector(0.0, 2.0, -3.0), FVector(-26.0, 26.0, 108.0), FVector(0.0, 0.08, 1.0), FVector(10.0, 48.0, 106.0))}, 1.10f, FVector(-1.0, 0.0, 0.0), 0.f},
		// repicar (repique): o báculo sobe e bate o pé no chão, e os sinos respondem; é o mais seco dos três cantos
		{{0.12f, 0.20f, 0.40f},
		 {Passo_(0.0f, -6.0f, FVector(0.0, -2.0, 3.0), FVector(-26.0, 22.0, 132.0), FVector(0.0, 0.3, 0.95), FVector(16.0, 30.0, 126.0)),
		  Passo_(2.0f, 12.0f, FVector(0.0, 7.0, -7.0), FVector(-24.0, 44.0, 90.0), FVector(0.0, 0.2, 0.98), FVector(14.0, 40.0, 112.0)),
		  Passo_(1.0f, 4.0f, FVector(0.0, 2.0, -2.0), FVector(-25.0, 34.0, 106.0), FVector(0.0, 0.1, 1.0), FVector(15.0, 34.0, 120.0))}, 0.80f, FVector(-1.0, 0.0, 0.0), 0.f},
		// coralizar (coro): os dois braços sobem e se abrem muito, a cabeça ergue e o peito abre: maior que o canto simples
		{{0.20f, 0.45f, 0.90f},
		 {Passo_(0.0f, -4.0f, FVector(0.0, -1.0, 0.0), FVector(-34.0, 22.0, 118.0), FVector(-0.1, 0.1, 1.0), FVector(34.0, 24.0, 118.0)),
		  Passo_(0.0f, -14.0f, FVector(0.0, -3.0, 3.0), FVector(-46.0, 25.0, 160.0), FVector(-0.3, 0.1, 0.95), FVector(46.0, 27.0, 160.0)),
		  Passo_(0.0f, -12.0f, FVector(0.0, -3.0, 2.0), FVector(-44.0, 24.0, 156.0), FVector(-0.28, 0.1, 0.95), FVector(44.0, 26.0, 156.0))}, 1.30f, FVector(-1.0, 0.0, 0.0), 0.f},
		// chamar (chamar de volta): o corpo se inclina para quem caiu, a mão livre estendida baixa e de palma para cima, e a traz ao peito
		{{0.20f, 0.40f, 0.80f},
		 {Passo_(4.0f, 6.0f, FVector(0.0, 2.0, -4.0), FVector(-26.0, 24.0, 104.0), FVector(0.0, 0.05, 1.0), FVector(16.0, 34.0, 118.0)),
		  Passo_(6.0f, 16.0f, FVector(0.0, 9.0, -8.0), FVector(-26.0, 28.0, 100.0), FVector(0.0, 0.1, 1.0), FVector(14.0, 62.0, 100.0)),
		  Passo_(3.0f, 4.0f, FVector(0.0, 1.0, -2.0), FVector(-26.0, 24.0, 106.0), FVector(0.0, 0.05, 1.0), FVector(16.0, 38.0, 122.0))}, 1.20f, FVector(-1.0, 0.0, 0.0), 0.f}};

	/** Aparar, respirar e consertar não encostam em ninguém: não seguram o número nem deixam rastro. */
	bool Acerta(EGolpe Qual)
	{
		return Qual != EGolpe::Nenhum && static_cast<int32>(Qual) < static_cast<int32>(EGolpe::Aparar);
	}

	float Suave(float X)
	{
		X = FMath::Clamp(X, 0.f, 1.f);
		return X * X * (3.f - 2.f * X);
	}

	FPasso Entre(const FPasso& A, const FPasso& B, float K)
	{
		const double D = static_cast<double>(K);
		FPasso P;
		P.Giro = FMath::Lerp(A.Giro, B.Giro, K);
		P.Inclina = FMath::Lerp(A.Inclina, B.Inclina, K);
		P.Peso = FMath::Lerp(A.Peso, B.Peso, K);
		P.Corte = FMath::Lerp(A.Corte, B.Corte, K);
		P.Quadril = A.Quadril + (B.Quadril - A.Quadril) * D;
		P.Mao = A.Mao + (B.Mao - A.Mao) * D;
		P.Lamina = A.Lamina + (B.Lamina - A.Lamina) * D;
		P.Outra = A.Outra + (B.Outra - A.Outra) * D;
		P.Plano = B.Plano;
		return P;
	}

	/** Entre a guarda e o golpe a lâmina passa por cima, à direita: pelo caminho reto ela cruzaria o próprio corpo. */
	FPasso PorFora(const FPasso& A, const FPasso& B, float K)
	{
		FPasso P = Entre(A, B, K);
		const double Oposto = FMath::Max(0.0, 0.35 - (A.Lamina.GetSafeNormal() | B.Lamina.GetSafeNormal()));
		const double Desvio = 4.0 * static_cast<double>(K * (1.f - K)) * Oposto;
		P.Lamina = (P.Lamina + FVector(-0.30, 0.40, 0.86) * Desvio).GetSafeNormal();
		P.Mao = P.Mao + FVector(-12.0, 18.0, 0.0) * Desvio;                    // e a mão se afasta do peito para ela passar
		return P;
	}

	/** O menor giro que leva uma direção à outra, até um limite em graus. */
	FQuat Arco(const FVector& De, const FVector& Para, double Maximo)
	{
		const FVector A = De.GetSafeNormal(), B = Para.GetSafeNormal(), Eixo = A ^ B;
		const double Seno = Eixo.Size();
		if (Seno < 1e-5) return FQuat::Identity;
		return FQuat(Eixo / Seno, FMath::Min(FMath::Atan2(Seno, A | B), FMath::DegreesToRadians(Maximo)));
	}

	// A cópia que a thread de animação lê: nada aqui toca no UBonecoAnim durante a avaliação.
	struct FBonecoProxy : public FAnimInstanceProxy
	{
		const UAnimSequence* Atual = nullptr;
		const UAnimSequence* Antes = nullptr;
		float TempoAtual = 0.f, TempoAntes = 0.f, Peso = 1.f;
		bool bRepeteAtual = true, bRepeteAntes = true;
		const UAnimSequence* Reacao = nullptr;
		const UAnimSequence* Punho = nullptr;
		float TempoDaReacao = 0.f;
		bool bHumano = false, bMaoFechada = false;
		// os dedos da mão da espada, lidos uma vez e guardados até o corpo mudar de detalhe
		TArray<TPair<FCompactPoseBoneIndex, FQuat>> Dedos;
		int32 DedosDe = -1;
		FPasso Golpe;
		float Firme = 0.f;
		FVector LaminaNaMao = FVector(0.0, 0.0, 1.0);
		FVector FioNaMao = FVector(1.0, 0.0, 0.0);
		FVector PeEsquerdo = FVector::ZeroVector, PeDireito = FVector::ZeroVector;

		explicit FBonecoProxy(UAnimInstance* Instancia) : FAnimInstanceProxy(Instancia) {}

		virtual void PreUpdate(UAnimInstance* Instancia, float DeltaSeconds) override
		{
			FAnimInstanceProxy::PreUpdate(Instancia, DeltaSeconds);
			const UBonecoAnim* B = CastChecked<UBonecoAnim>(Instancia);
			Atual = B->Atual;
			Antes = B->Antes;
			TempoAtual = B->TempoAtual;
			TempoAntes = B->TempoAntes;
			Peso = B->Peso;
			bRepeteAtual = B->bRepeteAtual;
			bRepeteAntes = B->bRepeteAntes;
			Reacao = B->Reacao_;
			Punho = B->Punho;
			TempoDaReacao = B->TempoDaReacao;
			bHumano = B->bHumano;
			bMaoFechada = B->bMaoFechada;
			Golpe = B->Golpe;
			LaminaNaMao = B->LaminaNaMao;
			FioNaMao = B->FioNaMao;
			Firme = B->Firme;
			PeEsquerdo = B->PeEsquerdo;
			PeDireito = B->PeDireito;
		}

		static void Pose(const UAnimSequence* Clipe, float Tempo, bool bRepete, FPoseContext& Saida)
		{
			FAnimationPoseData Dados(Saida);
			Clipe->GetAnimationPose(Dados, FAnimExtractContext(static_cast<double>(Tempo), true, {}, bRepete));
		}

		void LerOsDedos(const FPoseContext& Como)
		{
			const FBoneContainer& Ossos = Como.Pose.GetBoneContainer();
			DedosDe = Ossos.GetSerialNumber();
			Dedos.Reset();
			FPoseContext Mao(Como);
			Pose(Punho, 0.f, true, Mao);
			const auto Achar = [&Ossos](const FString& Nome)
			{
				const int32 I = Ossos.GetPoseBoneIndexForBoneName(FName(*Nome));
				return I == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Ossos.MakeCompactPoseIndex(FMeshPoseBoneIndex(I));
			};
			for (const TCHAR* Dedo : {TEXT("thumb"), TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky")})
				for (int32 k = 1; k <= 3; ++k)
				{
					// no clipe o indicador está no gatilho: aqui ele fecha como o dedo médio
					const FString Nome = FString::Printf(TEXT("%s_0%d_r"), Dedo, k);
					const FString Igual = FString(Dedo) == TEXT("index") ? FString::Printf(TEXT("middle_0%d_r"), k) : Nome;
					const FCompactPoseBoneIndex Para = Achar(Nome), De = Achar(Igual);
					if (Para.GetInt() != INDEX_NONE && De.GetInt() != INDEX_NONE) Dedos.Emplace(Para, Mao.Pose[De].GetRotation());
				}
		}

		static FCompactPoseBoneIndex Osso(const FPoseContext& P, const TCHAR* Nome)
		{
			const FBoneContainer& Ossos = P.Pose.GetBoneContainer();
			const int32 I = Ossos.GetPoseBoneIndexForBoneName(FName(Nome));
			return I == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Ossos.MakeCompactPoseIndex(FMeshPoseBoneIndex(I));
		}

		static FTransform NoCorpo(const FPoseContext& P, FCompactPoseBoneIndex I)
		{
			FTransform Soma = FTransform::Identity;
			for (; I.GetInt() != INDEX_NONE; I = P.Pose.GetBoneContainer().GetParentBoneIndex(I)) Soma = Soma * P.Pose[I];
			return Soma;
		}

		/** Gira um osso (e tudo o que vem depois dele) com um giro dito no espaço do corpo. */
		static void Girar(FPoseContext& P, FCompactPoseBoneIndex I, const FQuat& Giro)
		{
			const FQuat Pai = NoCorpo(P, P.Pose.GetBoneContainer().GetParentBoneIndex(I)).GetRotation();
			FQuat Novo = Pai.Inverse() * Giro * Pai * P.Pose[I].GetRotation();
			Novo.Normalize();
			P.Pose[I].SetRotation(Novo);
		}

		/** Dobra um braço ou uma perna até a ponta chegar ao alvo; Polo diz para onde aponta o cotovelo, ou o joelho. */
		static void Alcancar(FPoseContext& P, const TCHAR* Um, const TCHAR* Dois, const TCHAR* Tres, const FVector& Alvo, const FVector& ParaOnde, double W)
		{
			const FCompactPoseBoneIndex I = Osso(P, Um), J = Osso(P, Dois), K = Osso(P, Tres);
			if (I.GetInt() == INDEX_NONE || J.GetInt() == INDEX_NONE || K.GetInt() == INDEX_NONE) return;
			const FVector S = NoCorpo(P, I).GetLocation(), E = NoCorpo(P, J).GetLocation(), H = NoCorpo(P, K).GetLocation();
			const double A = (E - S).Size(), B = (H - E).Size();
			const FVector Vai = Alvo - S, D = Vai.GetSafeNormal();
			const double L = FMath::Clamp(Vai.Size(), 18.0, (A + B) * 0.985);
			FVector Polo = (E - (S + H) * 0.5).GetSafeNormal() * (1.0 - W) + ParaOnde * W;
			Polo = (Polo - D * (Polo | D)).GetSafeNormal();
			const double X = (A * A - B * B + L * L) / (2.0 * L), Y = FMath::Sqrt(FMath::Max(0.0, A * A - X * X));
			const FVector Meio = S + D * X + Polo * Y, Fim = S + D * L;
			Girar(P, I, Arco(E - S, Meio - S, 180.0));
			Girar(P, J, Arco(NoCorpo(P, K).GetLocation() - NoCorpo(P, J).GetLocation(), Fim - Meio, 180.0));
		}

		/** A guarda e os golpes, por cima do clipe: quadril, pés plantados, tronco, os dois braços e o fio da lâmina. */
		void Esgrimir(FPoseContext& P) const
		{
			const FCompactPoseBoneIndex Bacia = Osso(P, TEXT("pelvis")), Mao = Osso(P, TEXT("hand_r")), Outra = Osso(P, TEXT("hand_l"));
			const FCompactPoseBoneIndex PeE = Osso(P, TEXT("foot_l")), PeD = Osso(P, TEXT("foot_r"));
			if (Bacia.GetInt() == INDEX_NONE || Mao.GetInt() == INDEX_NONE || Outra.GetInt() == INDEX_NONE || PeE.GetInt() == INDEX_NONE || PeD.GetInt() == INDEX_NONE) return;
			const double W = Golpe.Peso, F = Firme, Giro = FMath::DegreesToRadians(static_cast<double>(Golpe.Giro)) * W, Inclina = FMath::DegreesToRadians(static_cast<double>(Golpe.Inclina)) * W;
			const FVector Alto(0.0, 0.0, 1.0), Lado(1.0, 0.0, 0.0);
			if (F > 0.001)
			{
				// parado, o quadril entra no golpe e os pés ficam onde estão; correndo, as pernas são do clipe
				const FTransform E = NoCorpo(P, PeE), D = NoCorpo(P, PeD);
				FTransform B = NoCorpo(P, Bacia);
				B.SetLocation(B.GetLocation() + Golpe.Quadril * (W * F));
				P.Pose[Bacia] = B.GetRelativeTransform(NoCorpo(P, P.Pose.GetBoneContainer().GetParentBoneIndex(Bacia)));
				Girar(P, Bacia, FQuat(Alto, Giro * 0.35 * F));
				Alcancar(P, TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l"), E.GetLocation() + PeEsquerdo * (W * F), FVector(0.25, 1.0, 0.0), F);
				Alcancar(P, TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r"), D.GetLocation() + PeDireito * (W * F), FVector(-0.25, 1.0, 0.0), F);
				Girar(P, PeE, E.GetRotation() * NoCorpo(P, PeE).GetRotation().Inverse());
				Girar(P, PeD, D.GetRotation() * NoCorpo(P, PeD).GetRotation().Inverse());
			}
			// três vértebras dividem o resto do giro, e o pescoço desfaz boa parte: a pessoa continua olhando para quem golpeia
			const double Resto = Giro * (1.0 - 0.35 * F);
			for (const TCHAR* Vertebra : {TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03")})
				if (const FCompactPoseBoneIndex V = Osso(P, Vertebra); V.GetInt() != INDEX_NONE) Girar(P, V, FQuat(Alto, Resto / 3.0) * FQuat(Lado, -Inclina / 3.0));
			if (const FCompactPoseBoneIndex V = Osso(P, TEXT("neck_01")); V.GetInt() != INDEX_NONE) Girar(P, V, FQuat(Alto, -Giro * 0.8) * FQuat(Lado, Inclina * 0.6));

			const FVector H = NoCorpo(P, Mao).GetLocation(), G = NoCorpo(P, Outra).GetLocation();
			Alcancar(P, TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), H + (Golpe.Mao - H) * W, FVector(-0.62, -0.45, -0.64), W);
			Alcancar(P, TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), G + (Golpe.Outra - G) * W, FVector(0.70, -0.35, -0.62), W);
			const FVector Agora = NoCorpo(P, Mao).GetRotation().RotateVector(LaminaNaMao);
			Girar(P, Mao, Arco(Agora, Agora * (1.0 - W) + Golpe.Lamina.GetSafeNormal() * W, 100.0));
			if (Golpe.Corte < 0.001f) return;
			// espada corta com o fio: a mão gira em torno da lâmina até ele apontar para onde ela vai
			const FQuat Giro_ = NoCorpo(P, Mao).GetRotation();
			const FVector L = Giro_.RotateVector(LaminaNaMao), Fio = Giro_.RotateVector(FioNaMao);
			FVector Para = Golpe.Plano ^ L;
			Para = (Para - L * (Para | L)).GetSafeNormal();
			Girar(P, Mao, FQuat(L, FMath::Atan2((Fio ^ Para) | L, Fio | Para) * static_cast<double>(Golpe.Corte)));
		}

		virtual bool Evaluate(FPoseContext& Output) override
		{
			const bool bFeito = Misturar(Output);
			if (!bHumano) return bFeito;
			// quem leva o corpo pelo mundo é o servidor: o clipe não arrasta a raiz
			const FCompactPoseBoneIndex Raiz(0);
			Output.Pose[Raiz] = Output.Pose.GetBoneContainer().GetRefPoseTransform(Raiz);
			if (bMaoFechada && Punho)
			{
				if (DedosDe != Output.Pose.GetBoneContainer().GetSerialNumber()) LerOsDedos(Output);
				for (const TPair<FCompactPoseBoneIndex, FQuat>& D : Dedos) Output.Pose[D.Key].SetRotation(D.Value);
			}
			if (Golpe.Peso > 0.001f) Esgrimir(Output);
			if (Reacao)
			{
				FPoseContext Mais(Output, true);
				Pose(Reacao, TempoDaReacao, false, Mais);
				FAnimationPoseData DadosSaida(Output);
				const FAnimationPoseData DadosMais(Mais);
				FAnimationRuntime::AccumulateLocalSpaceAdditivePose(DadosSaida, DadosMais, 1.f);
				Output.Pose.NormalizeRotations();
			}
			return true;
		}

		bool Misturar(FPoseContext& Output)
		{
			if (!Atual)
			{
				Output.ResetToRefPose();
				return true;
			}
			if (!Antes || Peso >= 1.f)
			{
				Pose(Atual, TempoAtual, bRepeteAtual, Output);
				return true;
			}
			FPoseContext A(Output), B(Output);
			Pose(Antes, TempoAntes, bRepeteAntes, A);
			Pose(Atual, TempoAtual, bRepeteAtual, B);
			const FAnimationPoseData DadosA(A), DadosB(B);
			FAnimationPoseData DadosSaida(Output);
			FAnimationRuntime::BlendTwoPosesTogether(DadosA, DadosB, 1.f - Peso, DadosSaida);
			return true;
		}
	};

	float Avancar(const UAnimSequence* Clipe, float Tempo, float Delta, bool bRepete)
	{
		const float Duracao = Clipe ? Clipe->GetPlayLength() : 0.f;
		if (Duracao <= 0.f) return 0.f;
		Tempo += Delta;
		return bRepete ? FMath::Fmod(Tempo, Duracao) : FMath::Min(Tempo, Duracao);
	}
}

void UBonecoAnim::Tocar(UAnimSequence* Novo, bool bRepetir, float Ritmo, float Mistura)
{
	if (!Novo) return;
	if (Novo == Atual && bRepetir && bRepeteAtual)
	{
		RitmoAtual = Ritmo;
		return;
	}
	Antes = Atual;
	TempoAntes = TempoAtual;
	RitmoAntes = RitmoAtual;
	bRepeteAntes = bRepeteAtual;
	Atual = Novo;
	TempoAtual = 0.f;
	RitmoAtual = Ritmo;
	bRepeteAtual = bRepetir;
	DuracaoDaMistura = Mistura;
	Peso = (Antes && Mistura > 0.f) ? 0.f : 1.f;
}

bool UBonecoAnim::Terminou() const
{
	return !Atual || (!bRepeteAtual && TempoAtual >= Atual->GetPlayLength() - 0.02f);
}

void UBonecoAnim::Somar(UAnimSequence* Reacao)
{
	if (!Reacao || !Reacao->IsValidAdditive()) return;       // um clipe comum somado deixaria o corpo do avesso
	Reacao_ = Reacao;
	TempoDaReacao = 0.f;
}

void UBonecoAnim::Golpear(EGolpe Qual)
{
	GolpeDeOnde = Golpe;                                        // emendar um golpe no outro parte de onde o braço está
	QualGolpe = Qual;
	TempoDoGolpe = 0.f;
	bProprio = true;
}

bool UBonecoAnim::GolpeComum()
{
	if (bProprio && QualGolpe != EGolpe::Nenhum)
	{
		const FGolpe& Meu = Golpes[static_cast<int32>(QualGolpe) - 1];
		if (Meu.Depois != EGolpe::Nenhum || TempoDoGolpe < (Meu.Manda > 0.f ? Meu.Manda : Meu.T[2])) return false;
	}
	const FGuarda& G = Guardas[static_cast<int32>(Guarda)];
	Golpear(++Alterna % 2 ? G.Um : G.Outro);
	bProprio = false;
	return true;
}

void UBonecoAnim::EmGuarda(EGuarda Qual, bool bArmado, float Velocidade)
{
	Guarda = Qual;
	FirmePedido = Velocidade < 60.f && bArmado ? 1.f : 0.f;
	GuardaPedida = !bArmado ? 0.f : Velocidade < 60.f ? 0.95f : 0.55f;       // correndo, os braços também correm
}

float UBonecoAnim::AteOContato() const
{
	return !Acerta(QualGolpe) ? 0.f : FMath::Max(0.f, Golpes[static_cast<int32>(QualGolpe) - 1].T[1] - TempoDoGolpe);
}

bool UBonecoAnim::Cortando() const
{
	if (!Acerta(QualGolpe)) return false;
	const FGolpe& G = Golpes[static_cast<int32>(QualGolpe) - 1];
	return TempoDoGolpe > G.T[0] * 0.9f && TempoDoGolpe < G.T[2];
}

void UBonecoAnim::SerHumano(UAnimSequence* MaoFechada)
{
	bHumano = true;
	Punho = MaoFechada;
}

void UBonecoAnim::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	if (Reacao_)
	{
		TempoDaReacao += DeltaSeconds;
		if (TempoDaReacao >= Reacao_->GetPlayLength()) Reacao_ = nullptr;
	}
	if (bHumano)
	{
		PesoDaGuarda = FMath::FInterpTo(PesoDaGuarda, GuardaPedida, DeltaSeconds, 7.f);
		Firme = FMath::FInterpTo(Firme, FirmePedido, DeltaSeconds, 9.f);
		const FGuarda& Minha = Guardas[static_cast<int32>(Guarda)];
		PeEsquerdo = PeEsquerdo + (Minha.PeEsquerdo - PeEsquerdo) * static_cast<double>(FMath::Min(1.f, DeltaSeconds * 8.f));
		PeDireito = PeDireito + (Minha.PeDireito - PeDireito) * static_cast<double>(FMath::Min(1.f, DeltaSeconds * 8.f));
		const bool bArte = static_cast<int32>(Guarda) >= static_cast<int32>(EGuarda::Mago);
		PesoDaConjura = FMath::FInterpTo(PesoDaConjura, bConjura ? 1.f : 0.f, DeltaSeconds, bConjura ? 9.f : 14.f);
		const bool bPrepara = !bArte || Preparo == EPreparo::Socorrer;
		FPasso Base = bPrepara && PesoDaConjura > 0.01f && Preparo != EPreparo::Nenhum ? Entre(Minha.Passo, Preparos[static_cast<int32>(Preparo) - 1], PesoDaConjura)
			: !bPrepara && PesoDaConjura > 0.01f ? Entre(Minha.Passo, Conjuras[static_cast<int32>(Guarda) - static_cast<int32>(EGuarda::Mago)], PesoDaConjura) : Minha.Passo;
		Base.Peso = PesoDaGuarda;
		// ninguém fica em guarda como estátua: o peito respira, o peso passa de um pé para o outro e a ponta da espada passeia
		if (Folego < 0.f) Folego = FMath::FRandRange(0.f, 40.f);
		const int32 Volta_ = FMath::FloorToInt32(Folego * 4.7f / UE_PI);
		Folego += DeltaSeconds;
		// a mão encosta na lâmina cada vez que a onda passa pelo zero
		if (bConjura && Preparo == EPreparo::Consertar && PesoDaConjura > 0.6f && FMath::FloorToInt32(Folego * 4.7f / UE_PI) != Volta_) ++Batidas;
		const double Ar = FMath::Sin(Folego * 1.75f), Peso_ = FMath::Sin(Folego * 0.83f), Outro = FMath::Sin(Folego * 0.47f + 1.3f);
		Base.Quadril = Base.Quadril + FVector(2.6 * Peso_, 1.3 * Outro, -1.2 * FMath::Abs(Peso_) + 0.5 * Ar);
		Base.Giro += static_cast<float>(2.8 * Peso_ + 1.2 * Outro);
		Base.Inclina += static_cast<float>(1.1 * Ar);
		Base.Mao = Base.Mao + FVector(1.1 * Peso_, 1.8 * Outro, 1.5 * Ar + 0.9 * Peso_);
		Base.Outra = Base.Outra + FVector(-0.8 * Peso_, 1.5 * Outro, 1.3 * Ar);
		if (bPrepara && Preparo == EPreparo::Consertar) Base.Outra.Z += 16.0 * static_cast<double>(PesoDaConjura) * FMath::Abs(FMath::Sin(Folego * 4.7f));      // três batidas
		Base.Lamina = Base.Lamina + FVector(0.05 * Outro, 0.0, 0.05 * Peso_ + 0.03 * Ar);
		if (QualGolpe == EGolpe::Nenhum) Golpe = Base;
		else
		{
			TempoDoGolpe += DeltaSeconds;
			if (const FGolpe& Este = Golpes[static_cast<int32>(QualGolpe) - 1]; Este.Depois != EGolpe::Nenhum && TempoDoGolpe >= Este.T[2]) Golpear(Este.Depois);
			const float T = TempoDoGolpe;
			const FGolpe& G = Golpes[static_cast<int32>(QualGolpe) - 1];
			FPasso Chave[3] = {G.Chaves[0], G.Chaves[1], G.Chaves[2]};
			for (FPasso& C : Chave)
			{
				C.Corte = G.Fio;
				C.Peso = 0.97f;
				C.Plano = G.Plano.IsNearlyZero() ? G.Chaves[0].Lamina ^ G.Chaves[1].Lamina : G.Plano;
			}
			if (T < G.T[0]) Golpe = PorFora(GolpeDeOnde, Chave[0], Suave(T / G.T[0]));
			else if (T < G.T[1])
			{
				const float K = (T - G.T[0]) / (G.T[1] - G.T[0]);
				Golpe = Entre(Chave[0], Chave[1], K * K);                              // acelera até o acerto
			}
			else if (T < G.T[2]) Golpe = Entre(Chave[1], Chave[2], 1.f - FMath::Pow(1.f - (T - G.T[1]) / (G.T[2] - G.T[1]), 2.2f));      // e perde força depois dele
			else
			{
				const float K = Suave((T - G.T[2]) / (G.Fim - G.T[2]));
				Base.Plano = Chave[2].Plano;
				Golpe = PorFora(Chave[2], Base, K);
				Golpe.Corte = G.Fio * FMath::Max(0.f, 1.f - 1.9f * K);
				if (T >= G.Fim) QualGolpe = EGolpe::Nenhum;
			}
		}
	}
	TempoAtual = Avancar(Atual, TempoAtual, DeltaSeconds * RitmoAtual, bRepeteAtual);
	if (Peso < 1.f)
	{
		TempoAntes = Avancar(Antes, TempoAntes, DeltaSeconds * RitmoAntes, bRepeteAntes);
		Peso = DuracaoDaMistura > 0.f ? FMath::Min(1.f, Peso + DeltaSeconds / DuracaoDaMistura) : 1.f;
	}
}

FAnimInstanceProxy* UBonecoAnim::CreateAnimInstanceProxy()
{
	return new FBonecoProxy(this);
}

void UBonecoAnim::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	delete static_cast<FBonecoProxy*>(InProxy);
}
