#include "Circuit/PVCircuitData.h"

#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PetitesVoitures.h"

bool FPVCircuitData::Load(FName Id, FPVCircuitData& Out)
{
	const FString Path = FPaths::ProjectContentDir() / TEXT("Circuits") / Id.ToString() + TEXT(".json");
	FString Text;
	FText Error;
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonObjectConverter::JsonObjectStringToUStruct(Text, &Out, 0, 0, false, &Error))
	{
		UE_LOG(LogPV, Error, TEXT("Circuit illisible : %s %s"), *Path, *Error.ToString());
		return false;
	}
	return true;
}
