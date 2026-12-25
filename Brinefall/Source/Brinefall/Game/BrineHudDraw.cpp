// The drawing tools every panel is made with.
#include "Engine/Texture2D.h"
#include "Fonts/CompositeFont.h"
#include "Fonts/FontCache.h"
#include "Framework/Application/SlateApplication.h"
#include "Game/BrineGame.h"
#include "Game/BrineHud.h"
#include "Game/BrineText.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"

FLinearColor BrineInk::Side(brine::Faction Faction)
{
	static const FLinearColor Sides[] = {FLinearColor(FColor(0x2b, 0xb3, 0xc6)), FLinearColor(FColor(0xdd, 0x4a, 0x1a)), FLinearColor(FColor(0xa8, 0xc8, 0x40)), FLinearColor(FColor(0x8f, 0x6a, 0xe6)), Salt};
	return Sides[FMath::Min(static_cast<int32>(Faction), 4)];
}

namespace
{

const TCHAR* const kSides[] = {TEXT("Meridian"), TEXT("Kharsa"), TEXT("Orchard"), TEXT("Boreal")};

/** The settings of M_Panel, which make_ui.py explains. */
struct FSkin
{
	FVector4f Cuts;
	FLinearColor Top;
	FLinearColor Bottom;
	float LineWide = 0;
	float LineAlpha = 0;
	float Glow = 0;
	float GlowWide = 1;
	float Gloss = 0;
	float Sheen = 0;
	float Hatch = 0;
	float MarkLeft = 0;
	float MarkBottom = 0;
	float Grain = 0.006f;
	float Soft = 0;
};

const FLinearColor kNone(0, 0, 0, 0);

/** In the order of ESkin. */
const FSkin kSkins[] = {
	{FVector4f(0, 0, 0, 0), kNone, kNone, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 24},                                                                     // Shadow
	{FVector4f(0, 0, 0, 0), {0.010f, 0.022f, 0.027f, 0.86f}, {0.003f, 0.008f, 0.011f, 0.94f}, 0, 0, 0.05f, 34, 0.012f},                             // Glass
	{FVector4f(22, 0, 22, 0), {0.012f, 0.026f, 0.031f, 0.80f}, {0.003f, 0.009f, 0.012f, 0.90f}, 1.2f, 0.34f, 0.035f, 46, 0.018f},                   // Sheet
	{FVector4f(0, 0, 14, 0), {0.012f, 0.024f, 0.028f, 0.97f}, {0.004f, 0.010f, 0.013f, 0.98f}, 1.1f, 0.42f, 0.05f, 22, 0.02f, 0, 0, 3},             // Tip
	{FVector4f(0, 0, 9, 0), {0.026f, 0.044f, 0.050f, 0.92f}, {0.007f, 0.014f, 0.018f, 0.96f}, 1.0f, 0.24f, 0.02f, 10, 0.01f},                       // Slot
	{FVector4f(0, 0, 9, 0), kNone, kNone, 1.4f, 0.95f, 0.20f, 9, 0.05f},                                                                            // SlotHot
	{FVector4f(0, 0, 9, 0), kNone, kNone, 2.0f, 1.0f, 0.42f, 9, 0.05f, 0.10f},                                                                      // SlotOn
	{FVector4f(10, 0, 10, 0), {0.022f, 0.040f, 0.046f, 0.90f}, {0.009f, 0.018f, 0.022f, 0.94f}, 1.1f, 0.34f, 0.015f, 14, 0.02f},                    // Button
	{FVector4f(10, 0, 10, 0), kNone, kNone, 1.5f, 1.0f, 0.24f, 15, 0.08f},                                                                          // ButtonHot
	{FVector4f(10, 0, 10, 0), {0, 0, 0, 0.25f}, {0, 0, 0, 0.25f}, 1.6f, 1.0f, 0.36f, 20, 0.10f},                                                    // ButtonOn
	{FVector4f(16, 0, 16, 0), {0.012f, 0.030f, 0.034f, 0.96f}, {0.010f, 0.022f, 0.026f, 0.96f}, 2.0f, 1.0f, 0.42f, 46, 0.24f, 0.20f},               // Primary
	{FVector4f(16, 0, 16, 0), kNone, kNone, 2.0f, 1.0f, 0.60f, 60, 0.30f},                                                                          // PrimaryHot
	{FVector4f(0, 0, 0, 0), {0.030f, 0.046f, 0.050f, 0.95f}, {0.010f, 0.018f, 0.021f, 0.95f}, 1.0f, 0.45f, 0, 1, 0, 0, 0, 0, 1.6f},                 // Key
	{FVector4f(10, 0, 10, 0), {0.003f, 0.008f, 0.010f, 0.92f}, {0.010f, 0.020f, 0.024f, 0.92f}, 1.1f, 0.35f, 0, 1},                                 // Field
	{FVector4f(10, 0, 10, 0), kNone, kNone, 1.6f, 1.0f, 0.24f, 14},                                                                                 // FieldOn
	{FVector4f(0, 0, 0, 0), kNone, kNone, 1.4f, 0.95f, 0.16f, 16, 0, 0, 0, 0, 0, 0},                                                                // Select
	{FVector4f(0, 0, 9, 0), kNone, kNone, 0, 0, 0, 1, 0, 0, 0.05f, 0, 0, 0},                                                                        // Work
};

FName MaterialPath(const TCHAR* Name) { return FName(*FString::Printf(TEXT("/Game/Art/Ui/%s.%s"), Name, Name)); }

} // namespace

// ---------------------------------------------------------------- pictures and materials

const FSlateBrush* SBrineHud::Art(const FString& Path) const
{
	if (const TSharedPtr<FSlateBrush>* Found = Icons.Find(Path)) return Found->Get();
	TSharedPtr<FSlateBrush> Brush;
	if (UTexture2D* Texture = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("%s.%s"), *Path, *FPaths::GetBaseFilename(Path)), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		Mode->Kept.Add(Texture);
		Brush = MakeShared<FSlateBrush>();
		Brush->SetResourceObject(Texture);
		Brush->ImageSize = FVector2f(Texture->GetSizeX(), Texture->GetSizeY());
	}
	else UE_LOG(LogTemp, Warning, TEXT("LogBrine interface: no picture %s"), *Path);
	Icons.Add(Path, Brush);
	return Brush.Get();
}

const FSlateBrush* SBrineHud::IconOf(const char* Name) const { return Art(TEXT("/Game/Art/Icons/I_") + BrineText::Name(Name).Replace(TEXT(" "), TEXT(""))); }

const FSlateBrush* SBrineHud::Skinned(const FString& Key, const TCHAR* Parent, TFunctionRef<void(UMaterialInstanceDynamic&)> Dress) const
{
	FSkinned& Skin = Skins.FindOrAdd(Key);
	if (!Skin.Brush)
	{
		UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, *MaterialPath(Parent).ToString());
		if (!Material) return nullptr;
		Skin.Material = UMaterialInstanceDynamic::Create(Material, Mode);
		Mode->Kept.Add(Skin.Material);
		Skin.Material->SetScalarParameterValue(TEXT("Scale"), static_cast<float>(SkinScale));
		Dress(*Skin.Material);
		Skin.Brush = MakeShared<FSlateBrush>();
		Skin.Brush->SetResourceObject(Skin.Material);
		Skin.Brush->ImageSize = FVector2f(64, 64);
	}
	return Skin.Brush.Get();
}

void SBrineHud::Box(const FArea& A, const FLinearColor& Colour) const { Picture(A, FCoreStyle::Get().GetBrush("GenericWhiteBox"), Colour); }

void SBrineHud::Picture(const FArea& A, const FSlateBrush* Brush, const FLinearColor& Tint) const
{
	const float Solid = Tint.A * Alpha;
	if (!Brush || Solid <= 0.002f || A.W <= 0 || A.H <= 0) return;
	FSlateDrawElement::MakeBox(*Out, Layer, Shape->ToPaintGeometry(FVector2f(A.W, A.H), FSlateLayoutTransform(FVector2f(A.X, A.Y))), Brush, ESlateDrawEffect::None, Tint.CopyWithNewOpacity(Solid));
}

void SBrineHud::Plate(const FArea& A, ESkin Skin, const FLinearColor& Accent, float Opacity, const FVector4f& Cuts) const
{
	if (Opacity * Alpha <= 0.002f) return;
	const FSkin& Look = kSkins[static_cast<int32>(Skin)];
	const FVector4f Corners = Cuts.X < 0 ? Look.Cuts : Cuts;
	const uint32 Key = static_cast<uint32>(Skin) << 27 ^ static_cast<uint32>(Corners.X) << 20 ^ static_cast<uint32>(Corners.Y) << 13 ^ static_cast<uint32>(Corners.Z) << 7 ^ static_cast<uint32>(Corners.W);
	FSkinned& Made = Plates.FindOrAdd(Key);
	if (!Made.Brush)
	{
		UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, *MaterialPath(TEXT("M_Panel")).ToString());
		if (!Material) return;
		UMaterialInstanceDynamic* Mine = UMaterialInstanceDynamic::Create(Material, Mode);
		Mode->Kept.Add(Mine);
		Mine->SetScalarParameterValue(TEXT("Scale"), static_cast<float>(SkinScale));
		Mine->SetVectorParameterValue(TEXT("Cuts"), FLinearColor(Corners.X, Corners.Y, Corners.Z, Corners.W));
		Mine->SetVectorParameterValue(TEXT("Top"), Look.Top);
		Mine->SetVectorParameterValue(TEXT("Bottom"), Look.Bottom);
		const TPair<const TCHAR*, float> Numbers[] = {{TEXT("LineWide"), Look.LineWide}, {TEXT("LineAlpha"), Look.LineAlpha}, {TEXT("Glow"), Look.Glow}, {TEXT("GlowWide"), Look.GlowWide}, {TEXT("Gloss"), Look.Gloss}, {TEXT("Sheen"), Look.Sheen}, {TEXT("Hatch"), Look.Hatch}, {TEXT("MarkLeft"), Look.MarkLeft}, {TEXT("MarkBottom"), Look.MarkBottom}, {TEXT("Grain"), Look.Grain}, {TEXT("Soft"), Look.Soft}};
		for (const TPair<const TCHAR*, float>& Number : Numbers) Mine->SetScalarParameterValue(Number.Key, Number.Value);
		Made.Material = Mine;
		Made.Brush = MakeShared<FSlateBrush>();
		Made.Brush->SetResourceObject(Mine);
		Made.Brush->ImageSize = FVector2f(64, 64);
	}
	Picture(A, Made.Brush.Get(), Accent.CopyWithNewOpacity(Opacity));
}

void SBrineHud::Shadow(const FArea& A, float Reach, float Opacity) const
{
	Plate({A.X - Reach, A.Y - Reach + 8, A.W + Reach * 2, A.H + Reach * 2}, ESkin::Shadow, FLinearColor(0, 0.003f, 0.005f), Opacity);
}

void SBrineHud::Blur(const FArea& A, float Strength) const
{
	Strength *= Alpha;
	if (Strength < 0.5f || A.W < 4 || A.H < 4) return;
	const FGeometry Child = Shape->MakeChild(FVector2f(A.W, A.H), FSlateLayoutTransform(FVector2f(A.X, A.Y)));
	const FSlateRect Bounds = Child.GetRenderBoundingRect();
	int32 Kernel = FMath::RoundToInt32(Strength * 3);
	const int32 Down = Kernel >= 96 ? 4 : Kernel >= 64 ? 3 : Kernel > 9 ? 2 : 0;
	int32 Wide = FMath::RoundToInt32(Bounds.GetSize().X);
	int32 High = FMath::RoundToInt32(Bounds.GetSize().Y);
	if (Down > 0)
	{
		Kernel /= Down;
		Wide = FMath::DivideAndRoundUp(Wide, Down);
		High = FMath::DivideAndRoundUp(High, Down);
		Strength /= Down;
	}
	Kernel = FMath::Clamp(Kernel | 1, 3, 255);
	Out->PushClip(FSlateClippingZone(Child));
	FSlateDrawElement::MakePostProcessBlur(*Out, Layer, FPaintGeometry(Bounds.GetTopLeft(), Bounds.GetSize(), Child.GetAccumulatedLayoutTransform().GetScale()), FVector4f(static_cast<float>(Kernel), Strength, static_cast<float>(Wide), static_cast<float>(High)), Down, FVector4f(0, 0, 0, 0));
	Out->PopClip();
}

void SBrineHud::Gauge(const FArea& A, double Full, const FLinearColor& Colour, float Step) const
{
	const int32 Every = FMath::RoundToInt32(Step);
	const FSlateBrush* Brush = Skinned(FString::Printf(TEXT("Bar%d"), Every), TEXT("M_Bar"), [Step](UMaterialInstanceDynamic& M) {
		M.SetScalarParameterValue(TEXT("Step"), Step);
		M.SetVectorParameterValue(TEXT("Cuts"), FLinearColor(0, 0, 2, 0));
	});
	if (!Brush || Alpha < 0.3f) return;
	// How solid it is says how full the bar is, so it can't fade.
	FSlateDrawElement::MakeBox(*Out, Layer, Shape->ToPaintGeometry(FVector2f(A.W, A.H), FSlateLayoutTransform(FVector2f(A.X, A.Y))), Brush, ESlateDrawEffect::None, Colour.CopyWithNewOpacity(static_cast<float>(FMath::Clamp(Full, 0.0, 1.0))));
}

void SBrineHud::Sweep(const FArea& A, double Done, const FLinearColor& Colour) const
{
	const FSlateBrush* Brush = Skinned(TEXT("Sweep"), TEXT("M_Sweep"), [](UMaterialInstanceDynamic& M) { M.SetVectorParameterValue(TEXT("Cuts"), FLinearColor(0, 0, 9, 0)); });
	if (Brush) FSlateDrawElement::MakeBox(*Out, Layer, Shape->ToPaintGeometry(FVector2f(A.W, A.H), FSlateLayoutTransform(FVector2f(A.X, A.Y))), Brush, ESlateDrawEffect::None, Colour.CopyWithNewOpacity(static_cast<float>(FMath::Clamp(Done, 0.0, 1.0))));
}

void SBrineHud::Beam(const FArea& A, const FLinearColor& Colour, float Opacity, bool bBoth, float Edge, float Bright) const
{
	Picture(A, Skinned(FString::Printf(TEXT("Beam%d-%d-%d"), bBoth, FMath::RoundToInt32(Edge * 100), FMath::RoundToInt32(Bright * 100)), TEXT("M_Beam"), [&](UMaterialInstanceDynamic& M) {
		M.SetScalarParameterValue(TEXT("Both"), bBoth ? 1.0f : 0.0f);
		M.SetScalarParameterValue(TEXT("Body"), 0.86f);
		M.SetScalarParameterValue(TEXT("Lines"), Edge);
		M.SetScalarParameterValue(TEXT("Bright"), Bright);
		M.SetVectorParameterValue(TEXT("Dark"), FLinearColor(0.003f, 0.009f, 0.012f, 1));
	}), Colour.CopyWithNewOpacity(Opacity));
}

void SBrineHud::Shade(const TCHAR* Kind, const FLinearColor& Colour, float Opacity) const
{
	// The dark behind the logo sits at a place that depends on how wide the window is.
	Picture({0, 0, Room.X, Room.Y}, Skinned(FString::Printf(TEXT("Shade%s%d"), Kind, FMath::RoundToInt32(Room.X)), TEXT("M_Shade"), [this, Kind](UMaterialInstanceDynamic& M) {
		const FString Which(Kind);
		const auto Set = [&M](const TCHAR* Name, float Value) { M.SetScalarParameterValue(Name, Value); };
		Set(TEXT("LeftWide"), 0.62f);
		Set(TEXT("LowHigh"), 0.35f);
		Set(TEXT("HighHigh"), 0.25f);
		if (Which == TEXT("Title"))
		{
			Set(TEXT("Left"), 0.93f);
			Set(TEXT("Low"), 0.72f);
			Set(TEXT("High"), 0.45f);
			Set(TEXT("Round"), 0.55f);
			Set(TEXT("SpotDark"), 0.80f);
			M.SetVectorParameterValue(TEXT("Spot"), FLinearColor(static_cast<float>((TitleLeft() + 330) / Room.X), static_cast<float>(230 / Room.Y), static_cast<float>(Room.X / 540), static_cast<float>(Room.Y / 200)));
		}
		else if (Which == TEXT("Menu"))
		{
			Set(TEXT("Flat"), 0.62f);
			Set(TEXT("Low"), 0.6f);
			Set(TEXT("High"), 0.5f);
			Set(TEXT("Round"), 0.6f);
		}
		else if (Which == TEXT("Play"))
		{
			// Just enough to seat the panels.
			Set(TEXT("Low"), 0.42f);
			Set(TEXT("LowHigh"), 0.24f);
			Set(TEXT("High"), 0.34f);
			Set(TEXT("HighHigh"), 0.13f);
		}
		else if (Which == TEXT("Curtain"))
		{
			Set(TEXT("Low"), 0.94f);
			Set(TEXT("LowHigh"), 0.52f);
			Set(TEXT("Round"), 0.35f);
		}
		else Set(TEXT("Round"), 1.0f);
	}), Colour.CopyWithNewOpacity(Opacity));
}

void SBrineHud::Scene(const FArea& A, brine::Faction Side, double Middle, float Opacity, float Colour, const FVector4f& Cuts, float FadeLow, float FadeLeft, float FadeHigh) const
{
	const int32 Which = FMath::Clamp(static_cast<int32>(Side), 0, 3);
	// The painting is twice as wide as it is high. Take the largest part of it that has this shape.
	const double Shown = A.W / FMath::Max(1.0, A.H) / 2;
	const double Wide = FMath::Min(1.0, Shown);
	const double Tall = FMath::Min(1.0, 1 / Shown);
	const double Left = FMath::Clamp(Middle - Wide / 2, 0.0, 1 - Wide);
	const double Top = (1 - Tall) * 0.75;
	const FString Key = FString::Printf(TEXT("Scene%d-%d-%d-%d-%d-%d-%d"), Which, FMath::RoundToInt32(Left * 500), FMath::RoundToInt32(Wide * 500), FMath::RoundToInt32(Tall * 500), FMath::RoundToInt32(Colour * 20), FMath::RoundToInt32(FadeLow * 100 + FadeLeft * 10000), FMath::RoundToInt32(Cuts.X * 100 + Cuts.Z));
	Picture(A, Skinned(Key, TEXT("M_Art"), [&](UMaterialInstanceDynamic& M) {
		const FString Name = FString::Printf(TEXT("H_%s"), kSides[Which]);
		UTexture2D* Texture = LoadObject<UTexture2D>(nullptr, *MaterialPath(*Name).ToString());
		M.SetTextureParameterValue(TEXT("Picture"), Texture);
		M.SetVectorParameterValue(TEXT("Rect"), FLinearColor(static_cast<float>(Left), static_cast<float>(Top), static_cast<float>(Left + Wide), static_cast<float>(Top + Tall)));
		M.SetVectorParameterValue(TEXT("Cuts"), FLinearColor(Cuts.X, Cuts.Y, Cuts.Z, Cuts.W));
		M.SetScalarParameterValue(TEXT("Colour"), Colour);
		M.SetScalarParameterValue(TEXT("FadeLow"), FadeLow);
		M.SetScalarParameterValue(TEXT("FadeLeft"), FadeLeft);
		M.SetScalarParameterValue(TEXT("FadeHigh"), FMath::Max(0.001f, FadeHigh));
	}), FLinearColor(1, 1, 1, Opacity));
}

void SBrineHud::Symbol(const TCHAR* Name, double X, double Y, double Size, const FLinearColor& Colour) const
{
	Picture({X - Size / 2, Y - Size / 2, Size, Size}, Art(FString(TEXT("/Game/Art/Ui/G_")) + Name), Colour);
}

void SBrineHud::Emblem(brine::Faction Side, double X, double Y, double Size, const FLinearColor& Colour) const
{
	Picture({X - Size / 2, Y - Size / 2, Size, Size}, Art(FString(TEXT("/Game/Art/Ui/E_")) + kSides[FMath::Clamp(static_cast<int32>(Side), 0, 3)]), Colour);
}

void SBrineHud::Badge(brine::Faction Side, double X, double Y, double Size, float Opacity) const
{
	Picture({X - Size / 2, Y - Size / 2, Size, Size}, Art(FString(TEXT("/Game/Art/Ui/B_")) + kSides[FMath::Clamp(static_cast<int32>(Side), 0, 3)]), FLinearColor(1, 1, 1, Opacity));
}

const FSlateBrush* SBrineHud::Seabed(brine::Seabed Kind) const
{
	return Skinned(FString::Printf(TEXT("Seabed%d"), static_cast<int32>(Kind)), TEXT("M_Map"), [Kind, this](UMaterialInstanceDynamic& M) {
		brine::Map Map;
		Map.generate(7, Kind);
		FBrineChart Chart;
		Chart.Survey(Map, 256);
		TArray<FColor> Pixels;
		// Halfway up the tide, so that the high ground stands out.
		Chart.Draw(Map, -0.4, Pixels);
		UTexture2D* Texture = FBrineChart::Blank(256, 256, PF_B8G8R8A8, true);
		FBrineChart::Upload(Texture, 256, 256, 4, Pixels.GetData());
		Mode->Kept.Add(Texture);
		M.SetTextureParameterValue(TEXT("Picture"), Texture);
		M.SetVectorParameterValue(TEXT("Cuts"), FLinearColor(0, 0, 14, 0));
	});
}

// ---------------------------------------------------------------- words

namespace
{

/** Letters stand at whole pixels, so at small sizes the game's own ones touch unless there's a full pixel to spare. */
FSlateFontInfo FontOf(const TSharedPtr<const FCompositeFont>& Own, bool bStrong, float Size, int32 Spacing, double Scale)
{
	FSlateFontInfo Font = Own ? FSlateFontInfo(Own, Size) : FCoreStyle::GetDefaultFontStyle(bStrong ? "Bold" : "Regular", Size);
	// The engine counts the space in thousandths of the size in points, and drops what's over a whole pixel.
	Font.LetterSpacing = Own && Size * Scale < 15 ? FMath::Max(Spacing, FMath::CeilToInt32(1010 / (Size * FMath::Min(Scale, 1.0)))) : Spacing;
	return Font;
}

} // namespace

/** Words laid out letter by letter. The engine's quick way of writing leaves out the space between letters. */
TSharedPtr<const FShapedGlyphSequence> SBrineHud::Laid(const FString& Text, float Size, EFace Face, int32 Spacing, bool bEdge) const
{
	const double Real = SkinScale > 0 ? SkinScale : 1;
	if (Words.Num() > 3000 || WordScale != Real)
	{
		Words.Reset();
		WordScale = Real;
	}
	const uint32 How = HashCombine(HashCombine(FMath::RoundToInt32(Size * 100), Spacing), static_cast<uint32>(Face) * 2 + bEdge);
	TSharedPtr<const FShapedGlyphSequence>& Is = Words.FindOrAdd({Text, How});
	if (Is && !Is->IsDirty()) return Is;
	FSlateFontInfo Font = FontOf(Face == EFace::Title ? TitleFont : Face == EFace::Label ? LabelFont : nullptr, Face == EFace::Strong, Size, Spacing, Real);
	if (bEdge) Font.OutlineSettings = FFontOutlineSettings(FMath::RoundToInt32(Outline), FLinearColor::White);
	Is = FSlateApplication::Get().GetRenderer()->GetFontCache()->ShapeUnidirectionalText(Text, Font, static_cast<float>(Real), TextBiDi::ETextDirection::LeftToRight, ETextShapingMethod::KerningOnly);
	return Is;
}

double SBrineHud::Write(const FString& Text, double X, double Y, float Size, const FLinearColor& Colour, float Align, EFace Face, int32 Spacing) const
{
	if (Text.IsEmpty()) return 0;
	const TSharedPtr<const FShapedGlyphSequence> Line = Laid(Text, Size, Face, Spacing, false);
	const FVector2f Wide = FVector2f(Line->GetMeasuredWidth(), Line->GetMaxTextHeight()) / static_cast<float>(WordScale);
	const FVector2f At(X - Wide.X * Align, Y - Wide.Y / 2);
	const float Solid = Colour.A * Alpha;
	if (Solid <= 0.004f) return Wide.X;
	const auto Put = [&](int32 On, const FVector2f& Where, const TSharedPtr<const FShapedGlyphSequence>& What, const FLinearColor& Ink, const FLinearColor& Edge) {
		FSlateDrawElement::MakeShapedText(*Out, On, Shape->ToPaintGeometry(Wide, FSlateLayoutTransform(Where)), ConstCastSharedPtr<FShapedGlyphSequence>(What).ToSharedRef(), ESlateDrawEffect::None, Ink, Edge);
	};
	// Outlined letters are set to the right by the width of their edge.
	if (Outline > 0) Put(Layer, At + FVector2f(static_cast<float>(-FMath::RoundToDouble(FMath::RoundToInt32(Outline) * WordScale) / WordScale), 1.5f), Laid(Text, Size, Face, Spacing, true), FLinearColor(0, 0, 0, 0.6f * Solid), FLinearColor(0, 0.004f, 0.006f, 0.55f * Solid));
	Put(Layer + 1, At, Line, Colour.CopyWithNewOpacity(Solid), FLinearColor::Transparent);
	return Wide.X;
}

double SBrineHud::Measured(const FString& Text, float Size, EFace Face, int32 Spacing) const
{
	return Text.IsEmpty() ? 0 : Laid(Text, Size, Face, Spacing, false)->GetMeasuredWidth() / WordScale;
}

double SBrineHud::WriteIn(const FString& Text, double X, double Y, double Width, float Size, const FLinearColor& Colour, float Align, EFace Face, int32 Spacing) const
{
	const double Wide = Measured(Text, Size, Face, Spacing);
	return Write(Text, X, Y, Wide > Width ? static_cast<float>(FMath::Max(6.0, FMath::FloorToDouble(Size * Width / Wide * 4) / 4)) : Size, Colour, Align, Face, Spacing);
}

double SBrineHud::Paragraph(const FString& Text, double X, double Y, double Width, float Size, const FLinearColor& Colour) const
{
	const double Step = Size * 1.75;
	double Tall = 0;
	TArray<FString> Rows;
	Text.ParseIntoArray(Rows, TEXT("\n"));
	const auto Put = [&](const FString& Line) {
		Write(Line, X, Y + Tall + Step / 2, Size, Colour);
		Tall += Step;
	};
	for (const FString& Row : Rows)
	{
		TArray<FString> Parts;
		Row.ParseIntoArray(Parts, TEXT(" "));
		FString Line;
		for (const FString& Word : Parts)
		{
			const FString Longer = Line.IsEmpty() ? Word : Line + TEXT(" ") + Word;
			if (!Line.IsEmpty() && Measured(Longer, Size) > Width)
			{
				Put(Line);
				Line = Word;
			}
			else Line = Longer;
		}
		Put(Line);
	}
	return Tall;
}

void SBrineHud::Lines(const TArray<FVector2f>& Points, const FLinearColor& Colour, float Width) const
{
	FSlateDrawElement::MakeLines(*Out, Layer, Shape->ToPaintGeometry(), Points, ESlateDrawEffect::None, Colour.CopyWithNewOpacity(Colour.A * Alpha), true, Width);
}

void SBrineHud::Circle(const FVector2D& At, double Radius, const FLinearColor& Colour, float Width, float Begin, float End) const
{
	TArray<FVector2f> Points;
	const int32 Steps = FMath::Max(3, FMath::CeilToInt32(40 * (End - Begin)));
	for (int32 i = 0; i <= Steps; ++i)
	{
		const double A = UE_TWO_PI * (Begin + (End - Begin) * i / Steps) - UE_HALF_PI;
		Points.Emplace(At.X + FMath::Cos(A) * Radius, At.Y + FMath::Sin(A) * Radius);
	}
	Lines(Points, Colour, Width);
}

double SBrineHud::KeyCap(const FString& Text, double X, double Y, float Align) const
{
	const double Wide = FMath::Max(24.0, Measured(Text, 9, EFace::Strong) + 14);
	const FArea A{X - Wide * Align, Y - 12, Wide, 24};
	Plate(A, ESkin::Key, BrineInk::Soft);
	Write(Text, A.Mid().X, Y - 0.5, 9, BrineInk::Bright, 0.5f, EFace::Strong);
	return Wide;
}

void SBrineHud::Chevrons(int32 Rank, double X, double Y, double Size) const
{
	for (int32 i = 0; i < Rank; ++i)
	{
		const float Down = static_cast<float>(Y + i * Size * 0.55);
		const float Half = static_cast<float>(Size / 2);
		Lines({FVector2f(X - Half, Down), FVector2f(X, Down - Half * 0.8f), FVector2f(X + Half, Down)}, BrineInk::Gold, 2.2f);
	}
}

// ---------------------------------------------------------------- movement

uint32 SBrineHud::KeyOf(const FArea& A, uint32 Salt)
{
	return HashCombine(HashCombine(GetTypeHash(FMath::RoundToInt32(A.X)), GetTypeHash(FMath::RoundToInt32(A.Y))), HashCombine(GetTypeHash(FMath::RoundToInt32(A.W)), Salt));
}

float SBrineHud::Ease(uint32 Key, float Target, float Rate) const
{
	FEase& Is = Eases.FindOrAdd(Key);
	if (Clock - Is.Seen > 0.3) Is.Value = 0;
	Is.Seen = Clock;
	Is.Value += (Target - Is.Value) * (1 - FMath::Exp(-Rate * Delta));
	if (FMath::Abs(Is.Value - Target) < 0.002f) Is.Value = Target;
	return Is.Value;
}

float SBrineHud::Entry(int32 Place) const
{
	const float T = FMath::Clamp(static_cast<float>((Clock - ShownAt - Place * 0.035) / 0.32), 0.0f, 1.0f);
	return 1 - FMath::Cube(1 - T);
}

// ---------------------------------------------------------------- things to click

bool SBrineHud::Hit(const FArea& A, TFunction<void(bool)> Click, const FTip& Tip) const
{
	const bool bHot = bHover && Hover.Same(A);
	Buttons.Add({A, MoveTemp(Click), Tip});
	return bHot;
}

bool SBrineHud::Push(const FArea& A, const FString& Label, TFunction<void(bool)> Click, EPush Kind, const TCHAR* Mark, const FTip& Tip) const
{
	const bool bLive = static_cast<bool>(Click);
	const bool bHot = Hit(A, MoveTemp(Click), Tip) && bLive;
	const float Hot = Ease(KeyOf(A, GetTypeHash(Label)), bHot ? 1 : 0, 18);
	const FLinearColor Accent = Me() >= 0 && Screen != EScreen::Setup ? BrineInk::Side(Make()) : BrineInk::Salt;
	const int32 Base = Layer;
	Plate(A, Kind == EPush::Primary ? ESkin::Primary : ESkin::Button, Kind == EPush::Primary ? Accent : bLive ? BrineInk::Soft : BrineInk::Dim, bLive ? 1 : 0.6f);
	++Layer;
	if (Kind == EPush::On) Plate(A, ESkin::ButtonOn, Accent);
	Plate(A, Kind == EPush::Primary ? ESkin::PrimaryHot : ESkin::ButtonHot, Accent, Hot);
	++Layer;
	const float Size = A.H > 54 ? 17 : A.H > 40 ? 13 : A.H > 30 ? 10.5f : 9;
	const double Wide = Measured(Label, Size, EFace::Title, 60);
	const double Room1 = Mark ? A.H * 0.62 : 0;
	const FLinearColor Ink = !bLive ? BrineInk::Dim * 1.5f : FMath::Lerp(Kind == EPush::Plain ? FLinearColor(0.62f, 0.70f, 0.69f) : BrineInk::Bright, FLinearColor::White, Hot);
	if (Mark) Symbol(Mark, A.Mid().X - Wide / 2 - (Label.IsEmpty() ? 0 : 4), A.Mid().Y, A.H * 0.46, Ink);
	WriteIn(Label, A.Mid().X + Room1 / 2, A.Mid().Y, A.W - 16 - Room1, Size, Ink.CopyWithNewOpacity(1), 0.5f, EFace::Title, 60);
	Layer = Base;
	return bHot;
}

bool SBrineHud::Tool(const FArea& A, const TCHAR* Mark, bool bOn, TFunction<void(bool)> Click, const FTip& Tip) const
{
	const bool bLive = static_cast<bool>(Click);
	const bool bHot = Hit(A, MoveTemp(Click), Tip) && bLive;
	const float Hot = Ease(KeyOf(A, 77), bHot ? 1 : 0, 18);
	const FLinearColor Accent = BrineInk::Side(Make());
	const int32 Base = Layer;
	Plate(A, ESkin::Slot, bLive ? BrineInk::Soft : BrineInk::Dim);
	++Layer;
	if (bOn) Plate(A, ESkin::SlotOn, Accent);
	Plate(A, ESkin::SlotHot, Accent, Hot);
	++Layer;
	Symbol(Mark, A.Mid().X, A.Mid().Y, A.H * (0.60 + 0.05 * Hot), !bLive ? BrineInk::Dim : bOn ? FLinearColor::White : FMath::Lerp(FLinearColor(0.55f, 0.63f, 0.62f), FLinearColor::White, Hot).CopyWithNewOpacity(1));
	Layer = Base;
	return bHot;
}

void SBrineHud::Choice(const FArea& A, TConstArrayView<const TCHAR*> Labels, int32 On, TFunction<void(int32)> Pick) const
{
	const int32 Base = Layer;
	const double Wide = A.W / Labels.Num();
	const FVector4f Square(0, 0, 0, 0);
	Plate(A, ESkin::Field, BrineInk::Soft, 1, Square);
	for (int32 i = 0; i < Labels.Num(); ++i)
	{
		Layer = Base + 1;
		const FArea Part{A.X + i * Wide, A.Y, Wide, A.H};
		const bool bHot = Hit(Part, Pick ? TFunction<void(bool)>([Pick, i](bool) { Pick(i); }) : nullptr) && Pick;
		const float Hot = Ease(KeyOf(Part, 5), bHot && i != On ? 1 : 0, 18);
		const float Is = Ease(KeyOf(Part, 6), i == On ? 1 : 0, 18);
		Plate(Part, ESkin::ButtonOn, BrineInk::Salt, Is * (Pick ? 1 : 0.4f), Square);
		Plate(Part, ESkin::ButtonHot, BrineInk::Soft, Hot, Square);
		++Layer;
		WriteIn(Labels[i], Part.Mid().X, Part.Mid().Y, Wide - 8, A.H > 34 ? 10.5f : 8.5f, i == On ? (Pick ? BrineInk::Bright : BrineInk::Soft) : Pick ? FMath::Lerp(BrineInk::Soft, BrineInk::Bright, Hot).CopyWithNewOpacity(1) : BrineInk::Dim, 0.5f, EFace::Title, 40);
	}
	Layer = Base;
}

int32 SBrineHud::Menu(double X, double Y, double Step, float Size, TConstArrayView<FEntry> Entries) const
{
	const int32 Base = Layer;
	const float Before = Alpha;
	MenuClicks.Reset();
	int32 Found = -1;
	for (int32 i = 0; i < Entries.Num(); ++i)
	{
		const FArea A{X - 24, Y + i * Step - Step / 2, 470, Step};
		if (Hit(A, Entries[i].Click)) Found = i;
		MenuClicks.Add(Entries[i].Click);
	}
	if (Found >= 0) Lit = Found;
	for (int32 i = 0; i < Entries.Num(); ++i)
	{
		const float In = Entry(i + 2);
		const float Hot = Ease(0x5e0 + i + static_cast<uint32>(Size) * 64, Lit == i ? 1 : 0, 13);
		const double Mid = Y + i * Step;
		Alpha = Before * In;
		Layer = Base;
		Beam({X - 24, Mid - Step * 0.44, 560, Step * 0.88}, BrineInk::Salt, Hot * 0.85f, false, 0.35f, 0.16f);
		++Layer;
		Box({X - 24, Mid - Step * 0.44, 4, Step * 0.88}, BrineInk::Salt.CopyWithNewOpacity(Hot));
		Write(Entries[i].Label, X + 16 * Hot - 40 * (1 - In), Mid, Size, FMath::Lerp(FLinearColor(0.50f, 0.58f, 0.575f), FLinearColor::White, Hot).CopyWithNewOpacity(1), 0, EFace::Title, 90);
	}
	Alpha = Before;
	Layer = Base;
	return Lit;
}

void SBrineHud::Slider(const TCHAR* Label, const FArea& A, float Value, TFunction<void(float)> Set) const
{
	const int32 Base = Layer;
	Write(Label, A.X, A.Mid().Y, 12, BrineInk::Bright, 0, EFace::Label, 40);
	const FArea Track{A.X + 210, A.Y, A.W - 280, A.H};
	const bool bHot = Hit(Track, [this, Track, Set](bool) { Set(static_cast<float>(FMath::Clamp((Mouse.X - Track.X - 8) / (Track.W - 16), 0.0, 1.0))); });
	Buttons.Last().bSlides = true;
	const float Hot = Ease(KeyOf(Track, 8), bHot ? 1 : 0, 18);
	Gauge({Track.X, Track.Mid().Y - 5, Track.W, 10}, Value, BrineInk::Salt, 0);
	++Layer;
	const FArea Knob{Track.X + 8 + (Track.W - 16) * Value - 7, Track.Mid().Y - 14, 14, 28};
	Plate(Knob, ESkin::Key, BrineInk::Salt, 1, FVector4f(4, 0, 4, 0));
	++Layer;
	Plate(Knob, ESkin::ButtonOn, BrineInk::Salt, 0.4f + 0.6f * Hot, FVector4f(4, 0, 4, 0));
	Write(FString::FromInt(FMath::RoundToInt32(Value * 100)), A.Right(), A.Mid().Y, 13, BrineInk::Bright, 1, EFace::Title);
	Layer = Base;
}

void SBrineHud::Heading(const FString& Title, const FString& Text, const FArea& A) const
{
	const float In = Entry(0);
	const float Before = Alpha;
	Alpha *= In;
	Box({A.X, A.Y - 25, 5, 52}, BrineInk::Salt);
	Write(Title, A.X + 24 - 30 * (1 - In), A.Y - 5, 34, BrineInk::Bright, 0, EFace::Title, 110);
	if (!Text.IsEmpty()) WriteIn(Text, A.X + 26, A.Y + 34, A.W - 30, 12, BrineInk::Soft);
	Alpha = Before;
}

// ---------------------------------------------------------------- the whole picture

int32 SBrineHud::OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Clip, FSlateWindowElementList& List, int32 First, const FWidgetStyle& Style, bool bEnabled) const
{
	Out = &List;
	Shape = &Geometry;
	Layer = First;
	Alpha = 1;
	Outline = 0;
	if (const double Now = Geometry.GetAccumulatedLayoutTransform().GetScale(); Now != SkinScale)
	{
		SkinScale = Now;
		for (auto& [Key, Skin] : Skins)
			if (Skin.Material) Skin.Material->SetScalarParameterValue(TEXT("Scale"), static_cast<float>(Now));
		for (auto& [Key, Skin] : Plates)
			if (Skin.Material) Skin.Material->SetScalarParameterValue(TEXT("Scale"), static_cast<float>(Now));
	}
	// Whatever is drawn last lies on top, and only that is lit.
	bHover = false;
	bool bClicks = false;
	for (int32 i = Buttons.Num() - 1; i >= 0 && !bHover; --i)
		if (Buttons[i].Area.Has(Mouse))
		{
			Hover = Buttons[i].Area;
			bHover = true;
			bClicks = static_cast<bool>(Buttons[i].Click);
		}
	if (!bHover || !bClicks) Sounded = FArea();
	else if (!Sounded.Same(Hover))
	{
		Sounded = Hover;
		Noise(TEXT("Hover"), 0.35f);
	}
	Buttons.Reset();
	if (Sim() && CurtainIs != ECurtain::Down)
	{
		const bool bOver = Screen == EScreen::Over;
		const bool bMatch = Screen == EScreen::Play || Screen == EScreen::Pause || bOver || ((Screen == EScreen::Settings || Screen == EScreen::Guide) && CameFrom == EScreen::Pause);
		if (bMatch)
		{
			PaintField();
			Layer += 3;
			Shade(TEXT("Play"), FLinearColor(0, 0.004f, 0.006f), 1);
			if (const float Left = static_cast<float>(1 - (Clock - FlashAt) / 1.6); Left > 0) Shade(TEXT("Flash"), Flash, Left * 0.55f);
			++Layer;
			PaintTide();
			PaintMap();
			if (!bOver)
			{
				PaintRoster();
				PaintNotes();
			}
			if (Me() >= 0)
			{
				PaintMoney();
				PaintSelection();
				PaintBuild();
			}
			Layer += 10;
			if (Screen == EScreen::Play) PaintHerald();
			Layer += 3;
			if (bChoosing && Playing()) PaintPaths();
			if (Screen == EScreen::Play) PaintTip();
		}
		Layer += 8;
		if (Screen == EScreen::Title) PaintTitle();
		if (Screen == EScreen::Setup) PaintSetup();
		if (Screen == EScreen::Online) PaintOnline();
		if (Screen == EScreen::Load) PaintLoad();
		if (Screen == EScreen::Settings) PaintSettings();
		if (Screen == EScreen::Guide) PaintGuide();
		if (Screen == EScreen::Pause) PaintPause();
		if (bOver) PaintOver();
		if (Screen != EScreen::Play)
		{
			Layer += 10;
			PaintTip();
		}
	}
	Layer += 10;
	if (CurtainIs != ECurtain::Up) PaintCurtain();
	Out = nullptr;
	Shape = nullptr;
	return Layer + 12;
}
