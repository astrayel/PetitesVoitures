#include "PVData.h"

#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PetitesVoitures.h"

TArray<FName> PVData::List(const TCHAR* Folder)
{
	TArray<FString> Files;
	IFileManager::Get().FindFiles(Files, *(FPaths::ProjectContentDir() / Folder / TEXT("*.json")), true, false);
	TArray<FName> Ids;
	for (const FString& File : Files)
	{
		// « _ » en tête : décor à usage interne, comme le garage.
		if (!File.StartsWith(TEXT("_")))
		{
			Ids.Add(*FPaths::GetBaseFilename(File));
		}
	}
	Ids.Sort(FNameLexicalLess());
	return Ids;
}

bool PVData::Read(const TCHAR* Folder, FName Id, FString& Out)
{
	// Un identifiant peut venir du réseau : jamais de chemin.
	const FString Name = Id.ToString();
	return !Name.Contains(TEXT("/")) && !Name.Contains(TEXT("\\")) && !Name.Contains(TEXT(".."))
		&& FFileHelper::LoadFileToString(Out, *(FPaths::ProjectContentDir() / Folder / Name + TEXT(".json")));
}

void PVData::ReportError(const TCHAR* Folder, FName Id, const FString& Error)
{
	UE_LOG(LogPV, Error, TEXT("Fiche illisible : %s/%s %s"), Folder, *Id.ToString(), *Error);
}
