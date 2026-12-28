#include "Race/PVReplay.h"

#include "Circuit/PVCircuit.h"
#include "Circuit/PVProp.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "Misc/Compression.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Net/PVLanSubsystem.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"
#include "Vehicle/PVCar.h"

namespace
{
	constexpr int32 Magic = 0x31525650; // « PVR1 »
	constexpr int32 FilmLimit = 512 << 20;

	void SerializeRotation(FArchive& Ar, FQuat4f& Rotation)
	{
		int16 Parts[4];
		const float In[4] = { Rotation.X, Rotation.Y, Rotation.Z, Rotation.W };
		for (int32 i = 0; i < 4; ++i)
		{
			Parts[i] = int16(FMath::RoundToInt(In[i] * 32767.f));
			Ar << Parts[i];
		}
		if (Ar.IsLoading())
		{
			Rotation = FQuat4f(Parts[0], Parts[1], Parts[2], Parts[3]).GetNormalized();
		}
	}
}

FArchive& operator<<(FArchive& Ar, FPVCarPose& Pose)
{
	Ar << Pose.State;
	if (Pose.State)
	{
		Ar << Pose.Location << Pose.Steer << Pose.Lap << Pose.Rank;
		SerializeRotation(Ar, Pose.Rotation);
	}
	return Ar;
}

FArchive& operator<<(FArchive& Ar, FPVPropPose& Pose)
{
	Ar << Pose.Key << Pose.Location << Pose.bBroken;
	SerializeRotation(Ar, Pose.Rotation);
	return Ar;
}

FArchive& operator<<(FArchive& Ar, FPVFrame& Frame)
{
	return Ar << Frame.Time << Frame.Cars << Frame.Props;
}

float FPVFilm::GetFinish() const
{
	const FPVFrame* First = Frames.FindByPredicate([this](const FPVFrame& Frame)
	{
		return Frame.Cars.ContainsByPredicate([this](const FPVCarPose& Pose) { return Pose.State && Pose.Lap >= Laps; });
	});
	return First ? First->Time : GetLength();
}

FString FPVFilm::GetFolder()
{
	return FPaths::ProjectSavedDir() / TEXT("Replays");
}

TArray<FString> FPVFilm::List()
{
	TArray<FString> Files;
	IFileManager::Get().FindFiles(Files, *(GetFolder() / TEXT("*.pvr")), true, false);
	Files.Sort([](const FString& A, const FString& B) { return A > B; });
	return Files;
}

bool FPVFilm::Transfer(const FString& File, bool bSave)
{
	const FString Path = GetFolder() / FPaths::GetCleanFilename(File);
	const auto Serialize = [this](FArchive& Ar)
	{
		int32 Check = Magic;
		Ar << Check;
		if (Check != Magic)
		{
			return false;
		}
		Ar << Circuit << Mode << Laps << Names << Looks << Frames;
		return !Ar.IsError();
	};
	TArray<uint8> Raw, Packed;
	if (bSave)
	{
		FMemoryWriter Writer(Raw);
		Serialize(Writer);
		int32 Size = FCompression::CompressMemoryBound(NAME_Oodle, Raw.Num());
		Packed.SetNumUninitialized(Size + sizeof(int32));
		*reinterpret_cast<int32*>(Packed.GetData()) = Raw.Num();
		if (!FCompression::CompressMemory(NAME_Oodle, Packed.GetData() + sizeof(int32), Size, Raw.GetData(), Raw.Num()))
		{
			return false;
		}
		Packed.SetNum(Size + sizeof(int32));
		return FFileHelper::SaveArrayToFile(Packed, *Path);
	}
	if (!FFileHelper::LoadFileToArray(Packed, *Path) || Packed.Num() < 8)
	{
		return false;
	}
	const int32 Size = *reinterpret_cast<const int32*>(Packed.GetData());
	if (Size <= 0 || Size > FilmLimit)
	{
		return false;
	}
	Raw.SetNumUninitialized(Size);
	if (!FCompression::UncompressMemory(NAME_Oodle, Raw.GetData(), Size, Packed.GetData() + sizeof(int32), Packed.Num() - sizeof(int32)))
	{
		return false;
	}
	FMemoryReader Reader(Raw);
	return Serialize(Reader);
}

TStatId UPVReplay::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UPVReplay, STATGROUP_Tickables);
}

void UPVReplay::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bPlaying)
	{
		Show(DeltaTime);
	}
	else if (const APVRace* Race = GetWorld()->GetGameState<APVRace>(); Race && GetWorld()->GetNetMode() != NM_DedicatedServer && !UPVLanSubsystem::IsServer())
	{
		Record(*Race);
	}
}

void UPVReplay::Record(const APVRace& Race)
{
	if (Race.Phase == EPVPhase::Finished)
	{
		if (Saved.IsEmpty() && Film.Frames.Num() > Rate * 5)
		{
			const APVCircuit* Circuit = APVCircuit::Get(GetWorld());
			Film.Circuit = Circuit ? Circuit->GetId() : NAME_None;
			Film.Mode = uint8(Race.Mode);
			Film.Laps = Race.Laps;
			Saved = FDateTime::Now().ToString(TEXT("%Y-%m-%d_%H-%M-%S_")) + Film.Circuit.ToString() + TEXT(".pvr");
			Film.Transfer(Saved, true);
		}
		return;
	}
	const double World = GetWorld()->GetTimeSeconds();
	if (!Race.IsRunning() || World < NextFrame)
	{
		return;
	}
	NextFrame = World + 1. / Rate;
	FPVFrame& Frame = Film.Frames.AddDefaulted_GetRef();
	Frame.Time = float(Race.GetElapsed());
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		if (const APVRacer* Racer = It->GetPlayerState<APVRacer>(); Racer && !Cars.Contains(*It))
		{
			Cars.Add(*It);
			Film.Names.Add(Racer->GetPlayerName());
			Film.Looks.Add(It->GetLoadout().ToText());
		}
	}
	for (const TWeakObjectPtr<APVCar>& Car : Cars)
	{
		FPVCarPose& Pose = Frame.Cars.AddDefaulted_GetRef();
		const APVRacer* Racer = Car.IsValid() ? Car->GetPlayerState<APVRacer>() : nullptr;
		if (Racer)
		{
			Pose.State = uint8(Car->GetEffect()) + 1;
			Pose.Location = FVector3f(Car->GetActorLocation());
			Pose.Rotation = FQuat4f(Car->GetActorQuat());
			Pose.Steer = int8(Car->GetSteer() * 127.f);
			Pose.Lap = Racer->Lap;
			Pose.Rank = Racer->Rank;
		}
	}
	for (TActorIterator<APVProp> It(GetWorld()); It; ++It)
	{
		// Une position infinie marque un objet cassé, déjà filmé comme tel.
		FVector* Last = Seen.Find(*It);
		const FVector Here = It->IsBroken() ? FVector(MAX_flt) : It->GetActorLocation();
		if (Last && Last->Equals(Here, 0.3))
		{
			continue;
		}
		Seen.Add(*It, Here);
		if (Last)
		{
			Frame.Props.Add({ FVector3f(It->GetKey()), FVector3f(It->GetActorLocation()), FQuat4f(It->GetActorQuat()), It->IsBroken() });
		}
	}
}

bool UPVReplay::Play(const FString& File, float From, float To, float InSpeed)
{
	if (!File.IsEmpty() && !Film.Transfer(File, false) || Film.Frames.IsEmpty())
	{
		return false;
	}
	bPlaying = true;
	Now = From;
	End = To;
	Speed = InSpeed;
	Shown = 0;
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		It->SetActorHiddenInGame(true);
	}
	Cars.Reset();
	for (int32 i = 0; i < Film.Looks.Num(); ++i)
	{
		Cars.Add(APVCar::SpawnPuppet(*GetWorld(), FPVLoadout::FromText(Film.Looks[i]), Film.Names[i]));
	}
	return true;
}

void UPVReplay::Stop()
{
	bPlaying = false;
	for (const TWeakObjectPtr<APVCar>& Puppet : Cars)
	{
		if (Puppet.IsValid())
		{
			Puppet->Destroy();
		}
	}
	Cars.Reset();
	for (TActorIterator<APVCar> It(GetWorld()); It; ++It)
	{
		It->SetActorHiddenInGame(false);
	}
}

void UPVReplay::ShowProps(const FPVFrame& Frame)
{
	if (Props.IsEmpty())
	{
		for (TActorIterator<APVProp> It(GetWorld()); It; ++It)
		{
			Props.Add(FVector3f(It->GetKey()), *It);
		}
	}
	for (const FPVPropPose& Pose : Frame.Props)
	{
		if (const TWeakObjectPtr<APVProp>* Prop = Props.Find(Pose.Key); Prop && Prop->IsValid())
		{
			(*Prop)->Pose(FTransform(FQuat(Pose.Rotation), FVector(Pose.Location)), Pose.bBroken);
		}
	}
}

void UPVReplay::Show(float DeltaTime)
{
	Now += DeltaTime * Speed;
	if (End > 0.f && Now >= End)
	{
		Stop();
		return;
	}
	Now = FMath::Clamp(Now, 0.f, Film.GetLength());
	const TArray<FPVFrame>& Frames = Film.Frames;
	const int32 Next = FMath::Clamp(Algo::UpperBoundBy(Frames, Now, &FPVFrame::Time), 1, FMath::Max(1, Frames.Num() - 1));
	const FPVFrame& A = Frames[Next - 1];
	const FPVFrame& B = Frames[FMath::Min(Next, Frames.Num() - 1)];
	const float Alpha = FMath::Clamp((Now - A.Time) / FMath::Max(0.001f, B.Time - A.Time), 0.f, 1.f);

	// Les vrais objets restent en place pendant un ralenti au milieu d'une partie.
	APVRace* Race = GetWorld()->GetGameState<APVRace>();
	const bool bCinema = Race && Race->bReplay;
	if (bCinema)
	{
		Race->StartTime = Race->GetServerWorldTimeSeconds() - Now;
		if (Next < Shown)
		{
			// Retour en arrière : tout remettre en place, puis rejouer jusqu'ici.
			for (TActorIterator<APVProp> It(GetWorld()); It; ++It)
			{
				It->ResetPose();
			}
			Shown = 0;
		}
		for (; Shown < Next; ++Shown)
		{
			ShowProps(Frames[Shown]);
		}
	}
	for (int32 i = 0; i < Cars.Num(); ++i)
	{
		APVCar* Car = Cars[i].Get();
		const bool bShown = Car && A.Cars.IsValidIndex(i) && B.Cars.IsValidIndex(i) && A.Cars[i].State;
		if (Car)
		{
			Car->SetActorHiddenInGame(!bShown);
		}
		if (!bShown)
		{
			continue;
		}
		const FPVCarPose& From = A.Cars[i];
		const FPVCarPose& To = B.Cars[i].State ? B.Cars[i] : From;
		const FVector Velocity = FVector(To.Location - From.Location) / FMath::Max(0.001f, B.Time - A.Time);
		Car->Pose(FTransform(FQuat(FQuat4f::Slerp(From.Rotation, To.Rotation, Alpha)), FVector(FMath::Lerp(From.Location, To.Location, Alpha))),
			Velocity, FMath::Lerp(From.Steer, To.Steer, Alpha) / 127.f, EPVEffect(From.State - 1), DeltaTime * Speed);
		if (APVRacer* Racer = Car->GetPlayerState<APVRacer>())
		{
			Racer->Lap = From.Lap;
			Racer->Rank = From.Rank;
		}
	}
}
