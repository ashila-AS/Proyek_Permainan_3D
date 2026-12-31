using Godot;

public partial class PemicuPindah : Area3D
{
	// Sinyal yang didengarkan Main.tscn
	[Signal] public delegate void PemainMasukEventHandler(string tujuan);

	// Ruang tujuan, diisi di Inspector: "Level1", "Aula", "Level2", "Level3"
	[Export] public string Tujuan = "";

	// Main bisa mematikan pemicu yang belum waktunya
	[Export] public bool Aktif = true;

	public override void _Ready()
	{
		AddToGroup("pemicu_pindah"); // supaya mudah ditemukan Main
		BodyEntered += OnBodyEntered;
	}

	// Dijalankan saat ada benda masuk ke zona
	private void OnBodyEntered(Node3D benda)
	{
		if (!Aktif) return;

		// Hanya pemain yang dihitung
		if (benda is Player)
		{
			GD.Print("Pemicu: pemain menuju " + Tujuan);
			EmitSignal(SignalName.PemainMasuk, Tujuan);
		}
	}
}
