using Godot;

public partial class Artefak : StaticBody3D
{
    [Export] public string Id = "vas";
    [Export] public string TeksPetunjuk = "Tekan E untuk mengambil";

    public static Artefak Dibawa;
    public Pedestal Tempat;

    public override void _Ready()
    {
        AddToGroup("interactable");
        CollisionLayer = 2;
    }

    public void Interact(Node pemain)
    {
        if (Dibawa != null) return;
        if (Tempat != null)
        {
            Tempat.Isi = null;
            Tempat.TeksPetunjuk = "Tekan E untuk menaruh";
            Tempat = null;
        }
        Dibawa = this;
        Visible = false;
        CollisionLayer = 0;
    }
}