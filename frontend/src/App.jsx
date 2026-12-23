import "./App.css";
import GenerateReactComponent from "./components/GenerateReactComponent";
import GenerateImage from "./components/GenerateImage";
import EditImage from "./components/EditImage";
import MediaLibrary from "./components/MediaLibrary";
import GenerateVideo from "./components/GenerateVideo";

const App = () => {
    return (
        <div className="App">
            <main className="App-main">
                <GenerateReactComponent />
                <GenerateImage />
                <EditImage />
                <GenerateVideo />
                <MediaLibrary />
            </main>
        </div>
    );
};

export default App;
